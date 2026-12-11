"""Deterministic driver strategy workflow and its LangChain tools."""

from collections import defaultdict
from typing import TypedDict

from langchain_core.tools import tool

try:
    from langgraph.graph import END, START, StateGraph
except ImportError:  # The deterministic workflow remains usable without LangGraph.
    END, START, StateGraph = "__end__", "__start__", None

from .data import AREAS, DAYS, demand_profile, driver_by_id, earnings_history
from .models import DemandPoint, EarningsStrategy, Opportunity


@tool
def query_driver_history(driver_id: str) -> list[dict]:
    """Read only the selected synthetic driver's own shift history."""
    driver_by_id(driver_id)
    rows = earnings_history(driver_id).to_dict("records")
    return [{**row, "Date": row["Date"].isoformat()} for row in rows]


@tool
def lookup_market_demand(day: str = "Friday", area: str = "Downtown") -> list[dict]:
    """Look up synthetic hourly demand and surge for a day and area."""
    rows = demand_profile(day, area).to_dict("records")
    return [DemandPoint(day=row["Day"], area=row["Area"], hour=row["Hour"],
                        demand=row["Demand"], surge_multiplier=row["Surge"]).model_dump()
            for row in rows]


@tool
def analyze_surge_pattern(day: str = "Friday", area: str = "Downtown") -> dict:
    """Summarize the strongest hourly demand and surge for a day and area."""
    rows = lookup_market_demand.invoke({"day": day, "area": area})
    peak = max(rows, key=lambda row: (row["demand"], row["surge_multiplier"]))
    return peak


class StrategyState(TypedDict, total=False):
    driver_id: str
    home_area: str
    history: list[dict]
    current_pattern: str
    market: list[dict]
    market_comparison: dict
    opportunity: dict
    strategy: dict


def load_driver(state: StrategyState) -> dict:
    return {"history": query_driver_history.invoke({"driver_id": state["driver_id"]})}


def analyze_pattern(state: StrategyState) -> dict:
    history = state["history"]
    if not history:
        return {"current_pattern": "No recorded shifts yet; recommendation uses the selected demo driver's home area and synthetic market demand."}
    mean_hours = sum(float(row["Hours"]) for row in history) / len(history)
    mean_rate = sum(float(row["Per hour"]) for row in history) / len(history)
    by_day: dict[str, list[float]] = defaultdict(list)
    by_area: dict[str, list[float]] = defaultdict(list)
    by_hour: dict[int, list[float]] = defaultdict(list)
    for row in history:
        rate = float(row["Per hour"])
        by_day[str(row["Day"])].append(rate)
        by_area[str(row["Area"])].append(rate)
        by_hour[int(row.get("Hour", 17))].append(rate)
    best_day = max(by_day, key=lambda key: sum(by_day[key]) / len(by_day[key]))
    best_area = max(by_area, key=lambda key: sum(by_area[key]) / len(by_area[key]))
    best_hour = max(by_hour, key=lambda key: sum(by_hour[key]) / len(by_hour[key]))
    return {"current_pattern": (
        f"Averages ${mean_rate:.2f}/hour over {mean_hours:.1f} hours per shift; "
        f"strongest recorded day is {best_day}, area is {best_area}, and start time is {best_hour:02}:00."
    )}


def fetch_market(state: StrategyState) -> dict:
    driver = driver_by_id(state["driver_id"])
    points = []
    for day in DAYS:
        for area in AREAS:
            points.extend(lookup_market_demand.invoke({"day": day, "area": area}))
    # Keep profile area in state so an empty-history driver has a sensible fallback.
    return {"market": points, "home_area": driver.home_area}


def compare_market(state: StrategyState) -> dict:
    history = state["history"]
    overall = sum(float(row["Per hour"]) for row in history) / len(history) if history else 24.0
    exact: dict[tuple[str, str, int], list[float]] = defaultdict(list)
    area_rates: dict[str, list[float]] = defaultdict(list)
    day_rates: dict[str, list[float]] = defaultdict(list)
    for row in history:
        rate = float(row["Per hour"])
        exact[(str(row["Day"]), str(row["Area"]), int(row.get("Hour", 17)))].append(rate)
        area_rates[str(row["Area"])].append(rate)
        day_rates[str(row["Day"])].append(rate)
    candidates = []
    home_area = state.get("home_area")
    for point in state["market"]:
        hour = int(point["hour"][:2])
        matching = exact.get((point["day"], point["area"], hour))
        if matching:
            personal_rate = sum(matching) / len(matching)
            evidence = "This matches your recorded day, area, and start time."
        elif area_rates.get(point["area"]):
            personal_rate = 0.65 * overall + 0.35 * (sum(area_rates[point["area"]]) / len(area_rates[point["area"]]))
            evidence = "This estimate blends your overall earnings with your recorded results in this area."
        elif day_rates.get(point["day"]):
            personal_rate = 0.75 * overall + 0.25 * (sum(day_rates[point["day"]]) / len(day_rates[point["day"]]))
            evidence = "This estimate blends your overall earnings with your recorded results on this day."
        else:
            personal_rate = overall
            if not history and point["area"] == home_area:
                evidence = f"You have no recorded shifts; {home_area} is your selected home area and the estimate uses synthetic market demand."
            else:
                evidence = "This estimate uses your overall recorded average as the personal baseline."
        # Demand and surge provide a bounded synthetic market adjustment; no external data is implied.
        market_factor = 1 + max(0, point["demand"] - 50) / 100 * 0.20 + max(0, point["surge_multiplier"] - 1) * 0.08
        estimate = personal_rate * market_factor
        home_area_bonus = 1.0 if not history and point["area"] == home_area else 0.0
        score = estimate * (0.82 + point["demand"] / 500) + (point["surge_multiplier"] - 1) * 1.5 + home_area_bonus
        candidates.append({**point, "personal_rate": personal_rate, "estimate": estimate,
                           "score": score, "evidence": evidence})
    if not candidates:
        raise ValueError("No market opportunities were available to compare")
    best = max(candidates, key=lambda item: (item["score"], item["demand"], item["surge_multiplier"]))
    return {"market_comparison": {**best, "baseline": overall}}


def identify_opportunity(state: StrategyState) -> dict:
    row = state["market_comparison"]
    uplift = max(0.0, row["estimate"] - row["baseline"])
    uplift_percent = uplift / row["baseline"] * 100 if row["baseline"] else 0.0
    start = int(row["hour"][:2])
    end = min(start + 3, 24)
    opportunity = Opportunity(
        day=row["day"], time_window=f"{start:02}:00–{end:02}:00", area=row["area"],
        demand_level="High" if row["demand"] >= 70 else "Moderate" if row["demand"] >= 45 else "Low",
        surge_multiplier=row["surge_multiplier"],
        reason=f"{row['evidence']} Synthetic market demand is {row['demand']}/100 with a {row['surge_multiplier']:.2f}× surge signal.",
        estimated_uplift=round(uplift, 2), estimated_uplift_percent=round(uplift_percent, 1),
        estimated_hourly_earnings=round(row["estimate"], 2),
        baseline_hourly_earnings=round(row["baseline"], 2),
        safety_note="Choose a legal, well-lit pickup area, take breaks, and only drive when rested.",
    )
    return {"opportunity": opportunity.model_dump()}


def draft_strategy(state: StrategyState) -> dict:
    opportunity = Opportunity.model_validate(state["opportunity"])
    strategy = EarningsStrategy(
        driver_id=state["driver_id"], current_pattern=state["current_pattern"],
        suggested_changes=[opportunity], projected_uplift=round(opportunity.estimated_uplift * 3, 2),
        safety_notes=[opportunity.safety_note],
    )
    return {"strategy": strategy.model_dump()}


def queue_driver_review(state: StrategyState) -> dict:
    """Check the proposed shift before presenting it for driver approval."""
    strategy = EarningsStrategy.model_validate(state["strategy"])
    for change in strategy.suggested_changes:
        start, end = (int(part[:2]) for part in change.time_window.split("–"))
        if not 0 <= start < end <= 24 or end - start > 3:
            raise ValueError("Suggested shifts must be no longer than three hours")
        if not change.safety_note or not strategy.safety_notes:
            raise ValueError("A strategy needs safety guidance before review")
    strategy.review_status = "pending_driver_review"
    return {"strategy": strategy.model_dump()}


class LocalWorkflow:
    """Execute the graph's deterministic nodes without LangGraph."""
    nodes = (load_driver, analyze_pattern, fetch_market, compare_market,
             identify_opportunity, draft_strategy, queue_driver_review)

    def invoke(self, state: StrategyState) -> StrategyState:
        result = dict(state)
        for node in self.nodes:
            result.update(node(result))
        return result


if StateGraph is not None:
    _graph = StateGraph(StrategyState)
    for name, node in (("load_driver", load_driver), ("analyze_pattern", analyze_pattern),
                       ("fetch_market", fetch_market), ("compare_market", compare_market),
                       ("identify_opportunity", identify_opportunity), ("draft_strategy", draft_strategy),
                       ("queue_driver_review", queue_driver_review)):
        _graph.add_node(name, node)
    _graph.add_edge(START, "load_driver")
    _graph.add_edge("load_driver", "analyze_pattern")
    _graph.add_edge("analyze_pattern", "fetch_market")
    _graph.add_edge("fetch_market", "compare_market")
    _graph.add_edge("compare_market", "identify_opportunity")
    _graph.add_edge("identify_opportunity", "draft_strategy")
    _graph.add_edge("draft_strategy", "queue_driver_review")
    _graph.add_edge("queue_driver_review", END)
    strategy_graph = _graph.compile()
else:
    strategy_graph = LocalWorkflow()


def build_strategy(driver_id: str) -> EarningsStrategy:
    """Run the workflow and validate the typed result."""
    driver_by_id(driver_id)
    result = strategy_graph.invoke({"driver_id": driver_id})
    return EarningsStrategy.model_validate(result["strategy"])
