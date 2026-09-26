"""Invariant and timing tests for the shared-budget decision model."""

from __future__ import annotations

from dataclasses import replace
import math
import unittest

from src.decision_model import DecisionInputs, simulate_strategy


def make_inputs(**overrides: object) -> DecisionInputs:
    values: dict[str, object] = {
        "home_value": 500_000.0,
        "loan_balance": 1_200.0,
        "initial_cash": 1_000.0,
        "initial_lump_sum": 100.0,
        "monthly_budget": 200.0,
        "annual_interest_rate": 0.0,
        "loan_term_months": 12,
        "horizon_months": 8,
        "annual_investment_return": 0.0,
    }
    values.update(overrides)
    return DecisionInputs(**values)  # type: ignore[arg-type]


class DecisionModelTests(unittest.TestCase):
    def test_initial_assets_and_monthly_budget_are_equal_across_allocations(self) -> None:
        inputs = make_inputs()
        results = [simulate_strategy(inputs, fraction) for fraction in (0.0, 0.4, 1.0)]

        month_zero_wealth = [
            result.ledger[0].nominal_wealth_gross for result in results
        ]
        self.assertEqual(month_zero_wealth, [month_zero_wealth[0]] * len(results))
        for result in results:
            self.assertAlmostEqual(
                result.ledger[0].initial_lump_to_debt
                + result.ledger[0].initial_lump_to_portfolio,
                inputs.initial_lump_sum,
            )
            self.assertEqual(
                [row.month for row in result.ledger], list(range(inputs.horizon_months + 1))
            )
            for row in result.ledger[1:]:
                self.assertAlmostEqual(row.net_budget_spent, inputs.monthly_budget)

        # With zero interest and investment return, allocating the same dollars
        # to either principal or investments preserves nominal wealth each month.
        for month in range(inputs.horizon_months + 1):
            wealths = [result.ledger[month].nominal_wealth_gross for result in results]
            self.assertTrue(all(math.isclose(wealth, wealths[0]) for wealth in wealths))

    def test_one_month_interest_payment_credit_and_month_end_contribution(self) -> None:
        principal = 1_200.0
        annual_rate = 0.12
        monthly_rate = annual_rate / 12
        months = 12
        payment = principal * monthly_rate / (1 - (1 + monthly_rate) ** -months)
        credit = principal * monthly_rate * 0.2
        leftover_budget = 80.0
        inputs = make_inputs(
            home_value=0.0,
            loan_balance=principal,
            initial_cash=0.0,
            initial_lump_sum=0.0,
            monthly_budget=payment - credit + leftover_budget,
            annual_interest_rate=annual_rate,
            loan_term_months=months,
            horizon_months=1,
            starting_portfolio=100.0,
            starting_portfolio_cost_basis=100.0,
            interest_relief_enabled=True,
            interest_relief_usable=True,
            interest_relief_rate=0.2,
            stock_gain_tax_rate=0.2,
            monthly_returns=(0.1,),
        )

        row = simulate_strategy(inputs, 0.5).ledger[1]
        self.assertAlmostEqual(row.interest, 12.0)
        self.assertAlmostEqual(row.interest_relief_credit, 2.4)
        self.assertAlmostEqual(row.contractual_payment, payment)
        self.assertAlmostEqual(row.extra_payment, 40.0)
        self.assertAlmostEqual(row.loan_balance, principal + 12.0 - payment - 40.0)
        self.assertAlmostEqual(row.investment_contribution, 40.0)
        # The existing portfolio earns the month's return before the end-month
        # contribution is added: (100 * 1.10) + 40, not (100 + 40) * 1.10.
        self.assertAlmostEqual(row.portfolio_gross, 150.0)
        self.assertAlmostEqual(row.portfolio_cost_basis, 140.0)
        self.assertAlmostEqual(row.taxable_gain, 10.0)
        self.assertAlmostEqual(row.hypothetical_liquidation_tax, 2.0)
        self.assertAlmostEqual(
            row.nominal_wealth_after_tax,
            row.nominal_wealth_gross - row.hypothetical_liquidation_tax,
        )
        self.assertAlmostEqual(row.net_budget_spent, inputs.monthly_budget)

    def test_interest_relief_changes_cash_not_contractual_amortization(self) -> None:
        common = make_inputs(
            initial_lump_sum=0.0,
            monthly_budget=250.0,
            annual_interest_rate=0.06,
            horizon_months=4,
            interest_relief_rate=0.2,
        )
        no_relief = simulate_strategy(
            replace(common, interest_relief_enabled=False, interest_relief_usable=True),
            0.0,
        )
        with_relief = simulate_strategy(
            replace(common, interest_relief_enabled=True, interest_relief_usable=True),
            0.0,
        )

        for before, after in zip(no_relief.ledger[1:], with_relief.ledger[1:]):
            self.assertAlmostEqual(before.contractual_payment, after.contractual_payment)
            self.assertAlmostEqual(before.loan_balance, after.loan_balance)
            self.assertAlmostEqual(before.gross_payment, after.gross_payment)
            self.assertGreater(after.interest_relief_credit, 0.0)
            self.assertAlmostEqual(
                after.investment_contribution - before.investment_contribution,
                after.interest_relief_credit,
            )
            self.assertAlmostEqual(before.net_budget_spent, common.monthly_budget)
            self.assertAlmostEqual(after.net_budget_spent, common.monthly_budget)

    def test_payoff_is_capped_and_freed_payment_is_invested(self) -> None:
        result = simulate_strategy(make_inputs(), 1.0)
        self.assertEqual(result.ledger[6].loan_balance, 0.0)
        self.assertAlmostEqual(result.ledger[6].contractual_payment, 100.0)
        self.assertAlmostEqual(result.ledger[6].extra_payment, 0.0)
        self.assertAlmostEqual(result.ledger[6].investment_contribution, 100.0)

        for row in result.ledger[7:]:
            self.assertEqual(row.loan_balance, 0.0)
            self.assertEqual(row.interest, 0.0)
            self.assertEqual(row.interest_relief_credit, 0.0)
            self.assertEqual(row.gross_payment, 0.0)
            self.assertAlmostEqual(row.investment_contribution, 200.0)
        self.assertTrue(all(row.loan_balance >= 0 for row in result.ledger))

    def test_liquidation_tax_is_only_on_positive_gains_and_never_refunds_losses(self) -> None:
        common = make_inputs(
            home_value=0.0,
            loan_balance=0.0,
            initial_cash=100.0,
            initial_lump_sum=100.0,
            monthly_budget=0.0,
            horizon_months=1,
            stock_gain_tax_rate=0.2,
        )
        gain = simulate_strategy(replace(common, monthly_returns=(0.1,)), 0.0).final
        loss = simulate_strategy(replace(common, monthly_returns=(-0.5,)), 0.0).final

        self.assertAlmostEqual(gain.portfolio_gross, 110.0)
        self.assertAlmostEqual(gain.taxable_gain, 10.0)
        self.assertAlmostEqual(gain.hypothetical_liquidation_tax, 2.0)
        self.assertAlmostEqual(gain.nominal_wealth_after_tax, 108.0)
        self.assertAlmostEqual(loss.portfolio_gross, 50.0)
        self.assertEqual(loss.taxable_gain, 0.0)
        self.assertEqual(loss.hypothetical_liquidation_tax, 0.0)
        self.assertEqual(loss.nominal_wealth_after_tax, loss.nominal_wealth_gross)

    def test_inflation_changes_real_display_not_nominal_ledger(self) -> None:
        nominal = simulate_strategy(make_inputs(horizon_months=12), 0.5)
        inflated = simulate_strategy(
            make_inputs(horizon_months=12, annual_inflation=0.1), 0.5
        )
        for before, after in zip(nominal.ledger, inflated.ledger):
            for field in (
                "loan_balance",
                "interest",
                "interest_relief_credit",
                "gross_payment",
                "investment_contribution",
                "net_budget_spent",
                "portfolio_gross",
                "nominal_wealth_gross",
                "nominal_wealth_after_tax",
            ):
                self.assertAlmostEqual(getattr(before, field), getattr(after, field))
        self.assertNotAlmostEqual(
            nominal.final.real_wealth_after_tax, inflated.final.real_wealth_after_tax
        )
        self.assertAlmostEqual(
            inflated.final.real_wealth_after_tax,
            inflated.final.nominal_wealth_after_tax / (1.1 ** (12 / 12)),
        )

    def test_monthly_drawdown_and_rate_shock_scenarios_are_explicit(self) -> None:
        market = simulate_strategy(
            make_inputs(
                home_value=0.0,
                loan_balance=0.0,
                initial_cash=100.0,
                initial_lump_sum=100.0,
                monthly_budget=0.0,
                horizon_months=3,
                monthly_returns=(0.1, -0.5, 0.1),
            ),
            0.0,
        )
        self.assertAlmostEqual(market.ledger[1].portfolio_gross, 110.0)
        self.assertAlmostEqual(market.ledger[2].portfolio_gross, 55.0)
        self.assertAlmostEqual(market.ledger[3].portfolio_gross, 60.5)

        rate_shock = simulate_strategy(
            make_inputs(
                initial_lump_sum=0.0,
                monthly_budget=500.0,
                horizon_months=3,
                monthly_interest_rates=(0.0, 0.12, 0.12),
            ),
            0.0,
        )
        self.assertEqual(rate_shock.ledger[1].interest, 0.0)
        self.assertAlmostEqual(rate_shock.ledger[2].interest, 11.0)
        self.assertGreater(rate_shock.ledger[2].contractual_payment, 100.0)
        self.assertAlmostEqual(rate_shock.ledger[2].net_budget_spent, 500.0)

    def test_zero_interest_and_zero_return(self) -> None:
        result = simulate_strategy(make_inputs(), 0.0)
        self.assertAlmostEqual(result.ledger[1].contractual_payment, 100.0)
        self.assertAlmostEqual(result.ledger[1].interest, 0.0)
        self.assertAlmostEqual(result.ledger[1].portfolio_gross, 200.0)
        self.assertTrue(all(math.isfinite(row.nominal_wealth_gross) for row in result.ledger))

    def test_invalid_inputs_and_infeasible_budget_are_rejected(self) -> None:
        invalid_updates = (
            {"home_value": -1.0},
            {"loan_balance": -1.0},
            {"initial_cash": -1.0},
            {"initial_lump_sum": -1.0},
            {"monthly_budget": -1.0},
            {"starting_portfolio": -1.0},
            {"emergency_reserve": -1.0},
            {"annual_interest_rate": -0.01},
            {"annual_investment_return": -1.0},
            {"interest_relief_rate": 1.01},
            {"stock_gain_tax_rate": -0.01},
            {"loan_term_months": 0},
            {"horizon_months": -1},
            {"monthly_returns": (0.0,)},
        )
        for updates in invalid_updates:
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                make_inputs(**updates)

        with self.assertRaises(ValueError):
            make_inputs(initial_cash=100.0, emergency_reserve=101.0)
        with self.assertRaises(ValueError):
            make_inputs(initial_cash=100.0, initial_lump_sum=91.0, emergency_reserve=10.0)
        with self.assertRaises(ValueError):
            make_inputs(monthly_budget=99.0, horizon_months=1)
        with self.assertRaises(ValueError):
            simulate_strategy(make_inputs(), -0.1)
        with self.assertRaises(ValueError):
            simulate_strategy(make_inputs(), 1.1)

    def test_non_finite_inputs_and_bad_scenario_rates_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            make_inputs(annual_investment_return=math.inf)
        with self.assertRaises(ValueError):
            make_inputs(monthly_returns=(0.0, -1.01) + (0.0,) * 6)
        with self.assertRaises(ValueError):
            make_inputs(monthly_interest_rates=(0.0, -0.01) + (0.0,) * 6)
        with self.assertRaises(ValueError):
            make_inputs(monthly_interest_rates=(0.0,))


if __name__ == "__main__":
    unittest.main()
