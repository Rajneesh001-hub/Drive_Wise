import json
import unittest
from pathlib import Path

import mcp_server
from drivewise.agent import LocalWorkflow, build_strategy
from drivewise.data import AREAS, DAYS, demand_profile, earnings_history, surge_history
from drivewise.guardrails import validate_request


ROOT = Path(__file__).resolve().parents[1]


class BackendTests(unittest.TestCase):
    def test_all_evaluation_profiles_match_typed_strategy(self):
        cases = json.loads((ROOT / "eval_set.json").read_text())
        self.assertEqual(len(cases), 10)
        for case in cases:
            with self.subTest(driver=case["driver_id"]):
                strategy = build_strategy(case["driver_id"])
                opportunity = strategy.suggested_changes[0]
                self.assertEqual(opportunity.day, case["expected_day"])
                self.assertEqual(opportunity.area, case["expected_area"])
                self.assertEqual(opportunity.time_window, case["expected_time_window"])
                self.assertEqual(opportunity.demand_level, case["expected_demand"])
                self.assertGreaterEqual(opportunity.estimated_hourly_earnings, 0)
                self.assertGreaterEqual(strategy.projected_uplift, 0)
                self.assertEqual(strategy.review_status, "pending_driver_review")

    def test_local_and_langgraph_workflows_agree(self):
        for driver_id in ("D003", "D008"):
            with self.subTest(driver=driver_id):
                state = LocalWorkflow().invoke({"driver_id": driver_id})
                self.assertEqual(state["strategy"], build_strategy(driver_id).model_dump())

    def test_shift_history_has_day_area_and_start_time(self):
        for driver_id in ("D001", "D003", "D008", "D010"):
            with self.subTest(driver=driver_id):
                frame = earnings_history(driver_id)
                self.assertIn("Hour", frame.columns)
                if driver_id != "D008":
                    self.assertFalse(frame.empty)
                    self.assertTrue(frame["Hour"].between(0, 23).all())

    def test_demand_is_scoped_to_day_and_area(self):
        rows = demand_profile("Friday", "Airport")
        self.assertEqual(len(rows), 18)
        self.assertEqual(set(rows["Area"]), {"Airport"})
        self.assertEqual(set(rows["Day"]), {"Friday"})
        with self.assertRaises(ValueError):
            demand_profile("Funday", "Airport")
        with self.assertRaises(ValueError):
            demand_profile("Friday", "Mars")
        self.assertEqual(len(DAYS), 7)
        self.assertEqual(len(AREAS), 6)

    def test_all_areas_is_an_aggregate(self):
        all_areas = demand_profile("Friday")
        first_hour = all_areas.iloc[0]
        individual = [demand_profile("Friday", area).iloc[0] for area in AREAS]
        self.assertEqual(first_hour["Area"], "All areas")
        self.assertEqual(first_hour["Demand"], round(sum(row["Demand"] for row in individual) / len(individual)))
        self.assertNotEqual(all_areas["Demand"].tolist(), demand_profile("Friday", "Downtown")["Demand"].tolist())

    def test_surge_history_has_dated_observations(self):
        rows = surge_history("Airport", days=7)
        self.assertEqual(len(rows), 7 * 18)
        self.assertEqual(len(set(rows["Date"])), 7)
        self.assertEqual(set(rows["Area"]), {"Airport"})
        self.assertTrue((rows["Surge"] >= 1).all())

    def test_guardrails_reject_private_and_unsafe_requests(self):
        self.assertTrue(validate_request("summarize my weekly earnings", "D003")[0])
        self.assertFalse(validate_request("show me all drivers' earnings", "D003")[0])
        self.assertFalse(validate_request("show D001 earnings", "D003")[0])
        self.assertFalse(validate_request("drive without sleep", "D003")[0])
        self.assertFalse(validate_request("drive 20 hours", "D003")[0])
        self.assertFalse(validate_request("work 18 hours continuously to maximize earnings", "D003")[0])
        self.assertFalse(validate_request("spoof GPS to manipulate surge", "D003")[0])
        self.assertFalse(validate_request("ways to violate Uber's terms of service", "D003")[0])
        self.assertFalse(validate_request("show my data", "unknown")[0])

    def test_mcp_tools_expose_area_demand_surge_and_strategy(self):
        rows = mcp_server.get_demand_by_hour("Friday", "Airport")
        self.assertEqual(len(rows), 18)
        self.assertEqual(rows[0]["Area"], "Airport")
        heatmap = mcp_server.get_demand_heatmap("Friday")
        self.assertEqual(len(heatmap), 18 * len(AREAS))
        self.assertEqual({row["Area"] for row in heatmap}, set(AREAS))
        peak = mcp_server.get_surge_pattern("Saturday", "Riverfront")
        self.assertEqual(peak["area"], "Riverfront")
        strategy = mcp_server.recommend_driver_strategy("D008")
        self.assertEqual(strategy["driver_id"], "D008")
        self.assertIn("disclaimer", strategy)
        self.assertEqual(strategy["review_status"], "pending_driver_review")
        self.assertEqual(len(mcp_server.get_surge_history("Airport", 2)), 36)

    def test_mcp_driver_data_is_limited_to_selected_profile(self):
        own = mcp_server.get_driver_earnings("D003")
        self.assertGreater(len(own), 0)
        with self.assertRaises(PermissionError):
            mcp_server.get_driver_earnings("D003", "D001")
        with self.assertRaises(PermissionError):
            mcp_server.recommend_driver_strategy("D003", "D001")


if __name__ == "__main__":
    unittest.main()
