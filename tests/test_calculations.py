"""Regression checks for the calculator's monthly schedules.

Run with: uv run python -m unittest discover -s tests -v
"""

import math
import unittest

from src.utils import (
    combined_property_and_stocks,
    mortgage_monthly,
    property_equity_over_time,
    stock_investment_monthly,
)


class CalculatorTests(unittest.TestCase):
    def test_zero_stock_return_is_linear_including_month_zero(self) -> None:
        df = stock_investment_monthly(1_000, 100, 0.0, 2)
        self.assertEqual(df["balance"][0], 1_000)
        self.assertEqual(df["balance"][-1], 3_400)
        self.assertEqual(df["returns_cum"][-1], 0)
        self.assertFalse(df["balance"].is_nan().any())

    def test_stock_loss_does_not_create_unearned_tax_refund(self) -> None:
        df = stock_investment_monthly(1_000, 0, -0.10, 1)
        self.assertAlmostEqual(df["balance"][-1], 900, places=6)
        self.assertAlmostEqual(df["stock_equity"][-1], 900, places=6)

    def test_zero_interest_amortization(self) -> None:
        df = mortgage_monthly(12_000, 0, 1)
        self.assertAlmostEqual(df["loan_payment"][1], 1_000)
        self.assertAlmostEqual(df["loan_balance"][-1], 0)
        self.assertEqual(df["tax_deduction"].sum(), 0)

    def test_zero_loan_is_valid(self) -> None:
        df = mortgage_monthly(0, 0, 1)
        self.assertEqual(df.height, 13)
        self.assertEqual(df["loan_balance"].sum(), 0)

    def test_nominal_payment_and_tax_deduction_are_separate(self) -> None:
        principal, rate, months = 2_000_000, 0.04, 25 * 12
        df = mortgage_monthly(principal, rate, 25, rentefradrag=True)
        monthly_rate = rate / 12
        expected_payment = (
            principal * monthly_rate / (1 - (1 + monthly_rate) ** -months)
        )
        self.assertAlmostEqual(df["loan_payment"][1], expected_payment, places=6)
        self.assertAlmostEqual(df["tax_deduction"][1], principal * monthly_rate * 0.22)
        self.assertAlmostEqual(
            df["net_cost"][1], expected_payment - df["tax_deduction"][1]
        )
        self.assertAlmostEqual(df["loan_balance"][-1], 0, places=5)

    def test_post_payoff_costs_are_zero_and_totals_are_finite(self) -> None:
        df = property_equity_over_time(3_000_000, 0.02, 500_000, 0.04, 1, 3)
        self.assertEqual(df["loan_balance"][-1], 0)
        for column in ("loan_payment", "interest", "tax_deduction", "net_cost"):
            self.assertEqual(df[column][-1], 0, column)
        self.assertTrue(math.isfinite(df["interest_cum"][-1]))
        self.assertTrue(math.isfinite(df["property_equity"][-1]))

    def test_combined_at_zero_rates(self) -> None:
        df = combined_property_and_stocks(
            property_price=3_000_000,
            annual_property_appreciation=0,
            loan_amount=500_000,
            annual_interest_rate=0,
            loan_term_years=1,
            initial_stock_investment=100_000,
            monthly_stock_investment=1_000,
            annual_stock_return=0,
            time_horizon_years=2,
        )
        self.assertAlmostEqual(df["total_net_worth"][0], 2_600_000)
        self.assertAlmostEqual(df["total_net_worth"][-1], 3_124_000)

    def test_invalid_rates_rejected(self) -> None:
        with self.assertRaises(ValueError):
            stock_investment_monthly(1_000, 100, -1, 5)
        with self.assertRaises(ValueError):
            mortgage_monthly(1_000, -0.01, 5)


if __name__ == "__main__":
    unittest.main()
