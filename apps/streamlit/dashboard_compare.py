# uv run -m streamlit run apps/streamlit/dashboard_compare.py --server.headless true

import plotly.express as px
import polars as pl
import polars.selectors as cs
import streamlit as st
from millify import millify

from src.utils import (
    combined_property_and_stocks,
)
from src.utils_dashboard import scenario_end_stats, scenario_sliders, stats_components


def main():
    st.set_page_config(
        page_title="Investment Comparison Dashboard",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    st.title("Property and investment scenario projections")
    st.caption(
        "Illustrations, not a pay-down-vs-invest recommendation. "
        "A and B may have different starting wealth and monthly budgets; "
        "other property costs are shown in monthly expenses only, not net worth."
    )

    # Common Parameters - sidebar
    st.sidebar.header("Shared Parameters")
    time_horizon_years = st.sidebar.slider(
        label="Projection horizon (years)", min_value=1, max_value=25, value=15
    )
    annual_inflation = st.sidebar.slider(
        label="Annual inflation (%)",
        min_value=0.0,
        max_value=10.0,
        value=2.0,
        step=0.1,
    )
    annual_stock_return = st.sidebar.slider(
        label="Annual stock return (%)",
        min_value=0.0,
        max_value=15.0,
        value=10.0,
        step=0.5,
    )
    annual_property_appreciation = st.sidebar.slider(
        label="Annual house value change (%)",
        min_value=0.0,
        max_value=8.0,
        value=5.0,
        step=0.1,
    )
    annual_interest_rate = st.sidebar.slider(
        label="Mortgage interest rate (%)",
        min_value=0.0,
        max_value=10.0,
        value=4.0,
        step=0.1,
    )
    rentefradrag = st.sidebar.checkbox(
        label="Include rentefradrag (22% tax deduction on interest)",
        value=True,
        help="The mortgage interest rate is adjusted to account for the tax deduction",
    )

    effective_interest_rate = (
        annual_interest_rate * (1 - 0.22) if rentefradrag else annual_interest_rate
    )
    st.sidebar.metric("Effective interest rate", f"{effective_interest_rate:.2f}%")

    # --- Scenario Inputs ---
    col1, col2 = st.columns(2, border=True)
    with col1:
        (
            property_price_1,
            loan_amount_1,
            loan_term_years_1,
            initial_stock_investment_1,
            monthly_stock_investment_1,
            monthly_other_property_costs_1,
        ) = scenario_sliders("A")

    # Alternative 2
    with col2:
        (
            property_price_2,
            loan_amount_2,
            loan_term_years_2,
            initial_stock_investment_2,
            monthly_stock_investment_2,
            monthly_other_property_costs_2,
        ) = scenario_sliders("B")

    # --- Calculate projections ---

    # Scenario 1: Current house + stocks
    scenario1_df = combined_property_and_stocks(
        property_price=property_price_1,
        annual_property_appreciation=annual_property_appreciation / 100,
        loan_amount=loan_amount_1,
        annual_interest_rate=annual_interest_rate / 100,
        loan_term_years=loan_term_years_1,
        initial_stock_investment=initial_stock_investment_1,
        monthly_stock_investment=monthly_stock_investment_1,
        annual_stock_return=annual_stock_return / 100,
        time_horizon_years=time_horizon_years,
        annual_inflation=annual_inflation / 100,
        rentefradrag=rentefradrag,
    )

    # Scenario 2: Bigger house
    scenario2_df = combined_property_and_stocks(
        property_price=property_price_2,
        annual_property_appreciation=annual_property_appreciation / 100,
        loan_amount=loan_amount_2,
        annual_interest_rate=annual_interest_rate / 100,
        loan_term_years=loan_term_years_2,
        initial_stock_investment=initial_stock_investment_2,
        monthly_stock_investment=monthly_stock_investment_2,
        annual_stock_return=annual_stock_return / 100,
        time_horizon_years=time_horizon_years,
        annual_inflation=annual_inflation / 100,
        rentefradrag=rentefradrag,
    )
    # --- Show scenario stats ---
    with col1:
        stats_components(
            df_scenario=scenario1_df,
            monthly_stock_investment=monthly_stock_investment_1,
            monthly_other_property_costs=monthly_other_property_costs_1,
            scenario="A",
            property_price=property_price_1,
            loan_amount=loan_amount_1,
            initial_stock_investment=initial_stock_investment_1,
        )
    with col2:
        stats_components(
            df_scenario=scenario2_df,
            monthly_stock_investment=monthly_stock_investment_2,
            monthly_other_property_costs=monthly_other_property_costs_2,
            scenario="B",
            property_price=property_price_2,
            loan_amount=loan_amount_2,
            initial_stock_investment=initial_stock_investment_2,
        )

    # --- Plot comparison ---
    st.subheader("Net Worth Comparison Over Time")

    # Prepare data for plotting
    plot_df = pl.DataFrame(
        {
            "month": scenario1_df["month"],
            "scenario_A": scenario1_df["total_net_worth"],
            "scenario_B": scenario2_df["total_net_worth"],
        }
    ).with_columns((pl.col("scenario_A") - pl.col("scenario_B")).alias("scenario_diff"))

    fig = px.line(
        plot_df,
        x="month",
        y=["scenario_A", "scenario_B", "scenario_diff"],
        labels={"value": "Net worth (inflation-adjusted)", "month": "Month"},
        title="Investment Scenarios Comparison",
    )
    max_month = plot_df["month"].max()
    year_ticks = list(range(0, max_month + 1, 12))
    fig.update_xaxes(
        tickmode="array",
        tickvals=year_ticks,
        ticktext=[str(y) for y in range(len(year_ticks))],
    )

    st.plotly_chart(fig, width="stretch")

    # --- Show comparison stats ---
    st.subheader("Final Values Compared")
    difference = (
        scenario1_df["total_net_worth"][-1] - scenario2_df["total_net_worth"][-1]
    )
    st.metric(
        "Difference (Scenario A - B)",
        millify(difference, precision=1),
        border=True,
        # delta=millify(difference, precision=1) if difference != 0 else "0",
    )

    scenario_end_stats(df_scenario=scenario1_df, scenario="A")
    scenario_end_stats(df_scenario=scenario2_df, scenario="B")

    # --- Show detailed tables ---
    st.subheader("Raw data tables - yearly display")

    numeric_cols = scenario1_df.select(cs.numeric()).columns

    st.write("**Scenario A:**")
    scenario1_yearly = scenario1_df.filter(
        (pl.col("month") % 12 == 0) | (pl.col("month") == 1)
    )
    st.dataframe(
        scenario1_yearly,
        column_config={
            col: st.column_config.NumberColumn(format="%d") for col in numeric_cols
        },
    )

    st.write("**Scenario B:**")
    scenario2_yearly = scenario2_df.filter(
        (pl.col("month") % 12 == 0) | (pl.col("month") == 1)
    )
    st.dataframe(
        scenario2_yearly,
        column_config={
            col: st.column_config.NumberColumn(format="%d") for col in numeric_cols
        },
    )


if __name__ == "__main__":
    main()
