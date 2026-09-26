"""Streamlit smoke and input-validation tests for the decision dashboard."""

from __future__ import annotations

import unittest

from streamlit.testing.v1 import AppTest


APP_PATH = "apps/streamlit/dashboard_compare.py"


def _input(app: AppTest, label: str):
    return next(widget for widget in app.number_input if widget.label == label)


class DecisionDashboardTests(unittest.TestCase):
    def test_default_app_renders_shared_budget_outcomes_and_sensitivities(self) -> None:
        app = AppTest.from_file(APP_PATH, default_timeout=30).run()

        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.dataframe), 2)
        self.assertEqual(
            list(app.dataframe[0].value["Strategy"]),
            ["Pay down debt", "Invest", "Split"],
        )
        self.assertEqual(
            list(app.dataframe[1].value["Simulation"]),
            [
                "Base return",
                "Low annual return",
                "High annual return",
                "One-month drawdown",
                "Mortgage rate shock",
            ],
        )
        self.assertEqual(len(app.get("plotly_chart")), 1)
        self.assertEqual(
            [metric.label for metric in app.metric],
            [
                "Contractual installment, month 1 (NOK)",
                "Modeled usable interest credit, month 1 (NOK)",
                "Same monthly after-tax budget in every strategy (NOK)",
                "Invest − paydown, nominal after-tax wealth (NOK)",
                "Selected split − paydown, nominal after-tax wealth (NOK)",
                "Selected split − invest, nominal after-tax wealth (NOK)",
            ],
        )
        self.assertIn("does not recommend a strategy", app.caption[0].value)
        self.assertIn("No employer-loan benefit", app.warning[0].value)
        self.assertIn("Sensitivity simulations", [item.value for item in app.subheader])

    def test_infeasible_monthly_budget_is_shown_without_simulating(self) -> None:
        app = AppTest.from_file(APP_PATH, default_timeout=30).run()
        _input(app, "Monthly after-tax budget for mortgage + saving (NOK)").set_value(1)
        app.run()

        self.assertEqual(len(app.exception), 0)
        self.assertTrue(
            any("monthly_budget cannot cover" in item.value for item in app.error)
        )
        self.assertEqual(len(app.dataframe), 0)

    def test_lump_sum_below_required_reserve_is_rejected_visibly(self) -> None:
        app = AppTest.from_file(APP_PATH, default_timeout=30).run()
        _input(app, "Cash available before the lump sum (NOK)").set_value(100_000)
        _input(app, "Cash reserve to keep aside (NOK)").set_value(75_000)
        _input(app, "Shared initial lump sum to allocate (NOK)").set_value(50_000)
        app.run()

        self.assertEqual(len(app.exception), 0)
        self.assertTrue(any("specified reserve" in item.value for item in app.warning))
        self.assertTrue(any("emergency reserve" in item.value for item in app.error))
        self.assertEqual(len(app.dataframe), 0)


if __name__ == "__main__":
    unittest.main()
