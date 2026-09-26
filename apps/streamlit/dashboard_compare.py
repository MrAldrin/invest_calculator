"""Shared-budget mortgage paydown and investment decision dashboard."""

from __future__ import annotations

from dataclasses import replace
import math

import plotly.graph_objects as go
import streamlit as st

from src.decision_model import DecisionInputs, DecisionResult, simulate_strategy


def _nok(amount: float) -> str:
    """Format a complete amount in Norwegian kroner without abbreviation."""
    return f"NOK {amount:,.0f}"


def _payoff_label(result: DecisionResult) -> str:
    """Describe when the modeled mortgage balance first reaches zero."""
    payoff_month = next(
        (row.month for row in result.ledger if row.loan_balance <= 0), None
    )
    if payoff_month is None:
        return "Not paid off within horizon"
    if payoff_month == 0:
        return "Already paid off"
    return f"Month {payoff_month} ({payoff_month / 12:.1f} years)"


def _final_values(result: DecisionResult) -> dict[str, str]:
    final = result.final
    return {
        "Loan balance (NOK)": _nok(final.loan_balance),
        "Portfolio, gross (NOK)": _nok(final.portfolio_gross),
        "Wealth, nominal gross (NOK)": _nok(final.nominal_wealth_gross),
        "Wealth, nominal after hypothetical tax (NOK)": _nok(
            final.nominal_wealth_after_tax
        ),
        "Wealth, inflation-adjusted after hypothetical tax (NOK)": _nok(
            final.real_wealth_after_tax
        ),
        "Hypothetical liquidation tax (NOK)": _nok(
            final.hypothetical_liquidation_tax
        ),
        "Loan payoff": _payoff_label(result),
    }


def _wealth_chart(results: dict[str, DecisionResult]) -> go.Figure:
    colors = {"Pay down debt": "#1f77b4", "Invest": "#d62728", "Split": "#2ca02c"}
    figure = go.Figure()
    for strategy, result in results.items():
        months = [row.month for row in result.ledger]
        figure.add_trace(
            go.Scatter(
                x=months,
                y=[row.nominal_wealth_after_tax for row in result.ledger],
                mode="lines",
                name=f"{strategy} — nominal",
                line={"color": colors[strategy]},
            )
        )
        figure.add_trace(
            go.Scatter(
                x=months,
                y=[row.real_wealth_after_tax for row in result.ledger],
                mode="lines",
                name=f"{strategy} — inflation-adjusted",
                line={"color": colors[strategy], "dash": "dash"},
            )
        )
    figure.update_layout(
        title="Hypothetical sale at each month: nominal and inflation-adjusted wealth",
        xaxis_title="Month",
        yaxis_title="Wealth (NOK)",
        yaxis_tickprefix="NOK ",
        yaxis_tickformat=",.0f",
        legend_title="Strategy and value basis",
        hovermode="x unified",
    )
    return figure


def _run_sensitivities(
    inputs: DecisionInputs,
    *,
    low_return: float,
    high_return: float,
    drawdown_month: int,
    drawdown_percent: float,
    rate_shock_month: int,
    rate_shock_percent: float,
    split_fraction: float,
) -> tuple[list[dict[str, str]], list[str]]:
    horizon = inputs.horizon_months
    base_monthly_return = math.expm1(
        math.log1p(inputs.annual_investment_return) / 12
    )
    drawdown_returns = [base_monthly_return] * horizon
    drawdown_returns[drawdown_month - 1] = -drawdown_percent / 100
    shocked_rates = [inputs.annual_interest_rate] * horizon
    for month in range(rate_shock_month - 1, horizon):
        shocked_rates[month] += rate_shock_percent / 100

    scenarios: list[tuple[str, dict[str, object]]] = [
        ("Base return", {}),
        ("Low annual return", {"annual_investment_return": low_return}),
        ("High annual return", {"annual_investment_return": high_return}),
        (
            "One-month drawdown",
            {"monthly_returns": tuple(drawdown_returns)},
        ),
        (
            "Mortgage rate shock",
            {"monthly_interest_rates": tuple(shocked_rates)},
        ),
    ]
    rows: list[dict[str, str]] = []
    errors: list[str] = []
    allocations = (
        ("Pay down debt", 1.0),
        ("Invest", 0.0),
        ("Split", split_fraction),
    )

    for scenario_name, changes in scenarios:
        try:
            scenario_inputs = replace(inputs, **changes)
            outcomes = {
                name: simulate_strategy(scenario_inputs, fraction)
                for name, fraction in allocations
            }
        except ValueError as exc:
            errors.append(f"{scenario_name}: {exc}")
            rows.append(
                {
                    "Simulation": scenario_name,
                    "Status": f"Not feasible: {exc}",
                }
            )
            continue

        paydown_wealth = outcomes["Pay down debt"].final.nominal_wealth_after_tax
        invest_wealth = outcomes["Invest"].final.nominal_wealth_after_tax
        split_wealth = outcomes["Split"].final.nominal_wealth_after_tax
        rows.append(
            {
                "Simulation": scenario_name,
                "Paydown — after-tax nominal wealth (NOK)": _nok(paydown_wealth),
                "Invest — after-tax nominal wealth (NOK)": _nok(invest_wealth),
                "Split — after-tax nominal wealth (NOK)": _nok(split_wealth),
                "Invest − paydown (NOK)": _nok(invest_wealth - paydown_wealth),
                "Split − paydown (NOK)": _nok(split_wealth - paydown_wealth),
                "Paydown payoff": _payoff_label(outcomes["Pay down debt"]),
                "Invest payoff": _payoff_label(outcomes["Invest"]),
                "Split payoff": _payoff_label(outcomes["Split"]),
            }
        )
    return rows, errors


def main() -> None:
    st.set_page_config(
        page_title="Mortgage paydown or invest?",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.title("Mortgage paydown vs investing: a shared-budget comparison")
    st.caption(
        "Illustrative comparison only — this dashboard does not recommend a strategy. "
        "Every strategy uses the same home, starting cash, initial lump sum, "
        "monthly after-tax budget, horizon, and return/tax assumptions."
    )
    st.warning(
        "No employer-loan benefit or employer-related tax is calculated. "
        "Those rules have not been human-verified. Tax settings below are editable "
        "illustrations, not statements of current Norwegian law or tax advice."
    )

    with st.sidebar:
        st.header("Shared household inputs")
        home_equity = st.number_input(
            "Current home equity, before this comparison (NOK)",
            min_value=0,
            max_value=10_000_000_000,
            value=2_000_000,
            step=100_000,
            help="Home value less the mortgage balance. The home value is held constant.",
        )
        loan_balance = st.number_input(
            "Mortgage balance (NOK)",
            min_value=0,
            max_value=10_000_000_000,
            value=3_000_000,
            step=100_000,
        )
        annual_interest_percent = st.slider(
            "Mortgage interest rate (% per year)",
            min_value=0.0,
            max_value=20.0,
            value=5.0,
            step=0.1,
        )
        loan_term_years = st.slider(
            "Remaining contractual mortgage term (years)",
            min_value=1,
            max_value=40,
            value=25,
        )
        initial_cash = st.number_input(
            "Cash available before the lump sum (NOK)",
            min_value=0,
            max_value=10_000_000_000,
            value=300_000,
            step=25_000,
            help="Unallocated cash remains as cash throughout this projection.",
        )
        emergency_reserve = st.number_input(
            "Cash reserve to keep aside (NOK)",
            min_value=0,
            max_value=10_000_000_000,
            value=100_000,
            step=25_000,
        )
        initial_lump_sum = st.number_input(
            "Shared initial lump sum to allocate (NOK)",
            min_value=0,
            max_value=10_000_000_000,
            value=100_000,
            step=25_000,
            help="The same lump sum is split between debt principal and investments.",
        )
        starting_portfolio = st.number_input(
            "Existing investment portfolio (NOK)",
            min_value=0,
            max_value=10_000_000_000,
            value=0,
            step=25_000,
            help="Held constant as a shared starting asset. Its cost basis defaults to its value.",
        )
        monthly_budget = st.number_input(
            "Monthly after-tax budget for mortgage + saving (NOK)",
            min_value=0,
            max_value=100_000_000,
            value=25_000,
            step=1_000,
            help=(
                "This total includes the contractual mortgage installment. After that "
                "installment (net of any enabled usable interest credit), the remainder "
                "is split between extra principal and investing."
            ),
        )
        horizon_years = st.slider(
            "Projection horizon (years)", min_value=1, max_value=40, value=20
        )
        paydown_percent = st.slider(
            "Share of lump sum and monthly surplus sent to extra mortgage paydown (%)",
            min_value=0,
            max_value=100,
            value=50,
            step=5,
            help="The remaining share goes to investment; after payoff it is all invested.",
        )
        split_fraction = paydown_percent / 100

        st.header("Return, inflation and sensitivity assumptions")
        annual_return_percent = st.slider(
            "Base assumed annual investment return (%)",
            min_value=-50.0,
            max_value=30.0,
            value=6.0,
            step=0.5,
        )
        low_return_percent = st.slider(
            "Low-return simulation: annual return (%)",
            min_value=-50.0,
            max_value=30.0,
            value=1.0,
            step=0.5,
        )
        high_return_percent = st.slider(
            "High-return simulation: annual return (%)",
            min_value=-50.0,
            max_value=30.0,
            value=10.0,
            step=0.5,
        )
        annual_inflation_percent = st.slider(
            "Assumed annual inflation for display only (%)",
            min_value=0.0,
            max_value=15.0,
            value=2.0,
            step=0.1,
        )
        drawdown_percent = st.slider(
            "One-month market drawdown size (%)",
            min_value=0.0,
            max_value=90.0,
            value=30.0,
            step=1.0,
            help="This replaces the normal monthly return in the selected stress month.",
        )
        horizon_months = horizon_years * 12
        drawdown_month = st.number_input(
            "Drawdown stress month (1 = first month)",
            min_value=1,
            max_value=horizon_months,
            value=min(24, horizon_months),
            step=1,
        )
        rate_shock_percent = st.slider(
            "Mortgage rate shock added in stress case (percentage points)",
            min_value=0.0,
            max_value=10.0,
            value=2.0,
            step=0.5,
        )
        rate_shock_month = st.number_input(
            "Rate shock begins in month (1 = first month)",
            min_value=1,
            max_value=horizon_months,
            value=min(24, horizon_months),
            step=1,
        )

        st.header("Illustrative tax settings — editable")
        model_interest_credit = st.checkbox(
            "Model a monthly interest-relief cash credit",
            value=True,
        )
        assume_credit_usable = st.checkbox(
            "Assume this credit is usable by this household",
            value=True,
        )
        interest_credit_percent = st.slider(
            "Illustrative usable interest-credit rate (%)",
            min_value=0.0,
            max_value=100.0,
            value=22.0,
            step=0.5,
        )
        stock_gain_tax_percent = st.slider(
            "Illustrative tax rate on positive stock gains (%)",
            min_value=0.0,
            max_value=100.0,
            value=30.0,
            step=0.5,
        )

    reserve_remaining = initial_cash - initial_lump_sum
    reserve_headroom = reserve_remaining - emergency_reserve
    if reserve_remaining < emergency_reserve:
        st.warning(
            "Reserve check: the lump sum leaves less cash than the specified reserve. "
            "These inputs are infeasible and will not be simulated; reduce the lump sum "
            "or increase available cash."
        )
    elif emergency_reserve == 0 or reserve_headroom <= 0:
        st.warning(
            f"Reserve check: {_nok(reserve_remaining)} remains after the lump sum, "
            f"with only {_nok(emergency_reserve)} designated as reserve. There is no "
            "cash above that reserve; the model does not judge whether it is adequate."
        )
    else:
        st.info(
            f"Reserve check: {_nok(reserve_remaining)} remains after the lump sum; "
            f"{_nok(emergency_reserve)} is designated reserve and "
            f"{_nok(reserve_headroom)} is above that amount. The model does not judge "
            "whether the reserve is adequate."
        )

    if low_return_percent > annual_return_percent or high_return_percent < annual_return_percent:
        st.error(
            "Return assumptions must be ordered low ≤ base ≤ high. Adjust the three "
            "return controls before comparing scenarios."
        )
        return

    inputs_values = {
        "home_value": home_equity + loan_balance,
        "loan_balance": loan_balance,
        "initial_cash": initial_cash,
        "initial_lump_sum": initial_lump_sum,
        "monthly_budget": monthly_budget,
        "annual_interest_rate": annual_interest_percent / 100,
        "loan_term_months": loan_term_years * 12,
        "horizon_months": horizon_months,
        "annual_investment_return": annual_return_percent / 100,
        "starting_portfolio": starting_portfolio,
        "emergency_reserve": emergency_reserve,
        "interest_relief_enabled": model_interest_credit,
        "interest_relief_usable": assume_credit_usable,
        "interest_relief_rate": interest_credit_percent / 100,
        "stock_gain_tax_rate": stock_gain_tax_percent / 100,
        "annual_inflation": annual_inflation_percent / 100,
    }
    try:
        inputs = DecisionInputs(**inputs_values)
        results = {
            "Pay down debt": simulate_strategy(inputs, 1.0),
            "Invest": simulate_strategy(inputs, 0.0),
            "Split": simulate_strategy(inputs, split_fraction),
        }
    except (TypeError, ValueError) as exc:
        st.error(f"These inputs cannot be simulated: {exc}")
        return

    initial_contractual_payment = results["Pay down debt"].ledger[1].contractual_payment
    effective_credit_enabled = (
        inputs.interest_relief_enabled and inputs.interest_relief_usable
    )
    initial_credit = (
        results["Pay down debt"].ledger[1].interest_relief_credit
        if effective_credit_enabled
        else 0.0
    )
    st.subheader("Shared cash-flow check")
    cash_columns = st.columns(3)
    cash_columns[0].metric(
        "Contractual installment, month 1 (NOK)", _nok(initial_contractual_payment)
    )
    cash_columns[1].metric(
        "Modeled usable interest credit, month 1 (NOK)", _nok(initial_credit)
    )
    cash_columns[2].metric(
        "Same monthly after-tax budget in every strategy (NOK)", _nok(monthly_budget)
    )
    st.caption(
        f"Home value is held at {_nok(home_equity + loan_balance)} (equity plus loan); "
        "home appreciation, maintenance, transaction costs, and employer-loan terms are "
        "not included. The lump sum, retained cash, starting portfolio, and monthly "
        "budget are common to all three simulations."
    )

    st.info(
        "Monthly timing: interest is calculated on the opening mortgage balance, then "
        "the scheduled installment is paid. If both interest-credit controls are on, "
        "the illustrative credit (interest × assumed rate) is treated as usable in that "
        "same month's cash budget. The remaining shared budget is split between extra "
        "principal and investing. Existing investments earn the month's return first; "
        "new contributions are added at month-end and begin earning returns the next "
        "month. Any amount capped by mortgage payoff goes to investment instead."
    )
    st.caption(
        "Positive stock gains are taxed as a hypothetical sale at the selected horizon "
        "for the result cards; every chart point shows a hypothetical sale at that "
        "month, not an actual monthly tax charge. Losses do not create a modeled tax "
        "refund. Inflation changes "
        "real-value display only, not cash flows or the nominal comparison."
    )

    st.subheader("Base-case results at the selected horizon")
    result_rows = []
    for name, result in results.items():
        result_rows.append({"Strategy": name, **_final_values(result)})
    st.dataframe(result_rows, hide_index=True, width="stretch")

    paydown_wealth = results["Pay down debt"].final.nominal_wealth_after_tax
    invest_wealth = results["Invest"].final.nominal_wealth_after_tax
    split_wealth = results["Split"].final.nominal_wealth_after_tax
    comparison_columns = st.columns(3)
    comparison_columns[0].metric(
        "Invest − paydown, nominal after-tax wealth (NOK)",
        _nok(invest_wealth - paydown_wealth),
    )
    comparison_columns[1].metric(
        "Selected split − paydown, nominal after-tax wealth (NOK)",
        _nok(split_wealth - paydown_wealth),
    )
    comparison_columns[2].metric(
        "Selected split − invest, nominal after-tax wealth (NOK)",
        _nok(split_wealth - invest_wealth),
    )
    st.plotly_chart(_wealth_chart(results), width="stretch")

    st.subheader("Sensitivity simulations")
    st.caption(
        f"Low/base/high use {low_return_percent:.1f}% / {annual_return_percent:.1f}% / "
        f"{high_return_percent:.1f}% annual investment returns. The drawdown replaces "
        f"the normal monthly return with −{drawdown_percent:.1f}% in month "
        f"{int(drawdown_month)} only; the base return applies in other months. The "
        f"rate-shock case adds {rate_shock_percent:.1f} percentage points from month "
        f"{int(rate_shock_month)} onward and re-amortizes the scheduled payment over "
        "the remaining contractual term. Values shown are horizon nominal after-tax "
        "wealth for the same three allocations."
    )
    sensitivity_rows, sensitivity_errors = _run_sensitivities(
        inputs,
        low_return=low_return_percent / 100,
        high_return=high_return_percent / 100,
        drawdown_month=int(drawdown_month),
        drawdown_percent=drawdown_percent,
        rate_shock_month=int(rate_shock_month),
        rate_shock_percent=rate_shock_percent,
        split_fraction=split_fraction,
    )
    st.dataframe(sensitivity_rows, hide_index=True, width="stretch")
    for error in sensitivity_errors:
        st.warning(f"Sensitivity simulation is infeasible: {error}")

    st.caption(
        "Comparison only, not financial, investment, mortgage, or tax advice. "
        "Review household liquidity, product-specific costs and risks, and current "
        "Norwegian tax/employer-loan rules with qualified people before acting."
    )


if __name__ == "__main__":
    main()
