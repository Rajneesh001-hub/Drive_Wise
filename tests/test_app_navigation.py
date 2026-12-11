import unittest

from streamlit.testing.v1 import AppTest


class AppNavigationTests(unittest.TestCase):
    def test_strategy_buttons_navigate_after_adoption(self):
        app = AppTest.from_file("../app.py", default_timeout=30).run()
        app.button(key="login_continue").click().run()
        app.button(key="dashboard_strategy").click().run()
        self.assertEqual(app.session_state["page"], "My Strategy")

        app.button(key="adopt-strategy").click().run()
        self.assertEqual(app.session_state["adopted_driver_id"], app.session_state["driver_id"])

        app.button(key="strategy-back-dashboard").click().run()
        self.assertEqual(app.session_state["page"], "Dashboard")
        self.assertFalse(app.exception)


if __name__ == "__main__":
    unittest.main()
