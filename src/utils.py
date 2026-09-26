import functools
import math
import os
import time

import polars as pl

ENABLE_PROFILING = os.environ.get("ENABLE_TIMER", "").lower() in ("1", "true", "yes")


def timer(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        if not ENABLE_PROFILING:
            return func(*args, **kwargs)
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed = time.perf_counter() - start
            print(f"{func.__name__} took {elapsed:.6f}s")

    return wrapper


def apply_inflation(
    df: pl.DataFrame, annual_inflation: float, columns: list[str]
) -> pl.DataFrame:
    if annual_inflation == 0.0:
        return df

    monthly_inflation = (1 + annual_inflation) ** (1 / 12) - 1
    # Assumes df has a "month" column starting at 0. This speeds up computation.
    inflation_factor = (1 + monthly_inflation) ** pl.col("month")
    df = df.with_columns(
        [(pl.col(col) / inflation_factor).alias(col) for col in columns]
    )

    return df


@timer
def stock_investment_monthly(
    initial_investment: float,
    monthly_contribution: float,
    annual_return: float,
    years: int,
    annual_inflation: float = 0.0,
    tax_rate: float = 0.3784,  # 37.84% tax on returns
) -> pl.DataFrame:
    if years < 0 or annual_return <= -1 or annual_inflation <= -1:
        raise ValueError("Years must be nonnegative and annual rates must exceed -100%")
    if any(
        not math.isfinite(v)
        for v in (
            initial_investment,
            monthly_contribution,
            annual_return,
            annual_inflation,
        )
    ):
        raise ValueError("Amounts and rates must be finite")
    n_months = years * 12
    monthly_return = (1 + annual_return) ** (1 / 12) - 1

    # Create base dataframe with months
    df = pl.DataFrame(
        {
            "month": pl.arange(0, n_months + 1, eager=True),
        }
    )

    if abs(monthly_return) < 1e-9:
        balance_expr = initial_investment + monthly_contribution * pl.col("month")
    else:
        balance_expr = initial_investment * (
            (1 + monthly_return) ** pl.col("month")
        ) + monthly_contribution * (
            ((1 + monthly_return) ** pl.col("month") - 1) / monthly_return
        )

    df = (
        df.with_columns(
            [
                (pl.col("month") // 12).alias("year"),
                balance_expr.alias("balance"),
                (initial_investment + monthly_contribution * pl.col("month")).alias(
                    "contributions_cum"
                ),
            ]
        )
        .with_columns(
            [
                (pl.col("balance") - pl.col("contributions_cum")).alias("returns_cum"),
            ]
        )
        .with_columns(
            [
                (
                    pl.col("returns_cum")
                    - pl.col("returns_cum").clip(lower_bound=0) * tax_rate
                ).alias("returns_after_tax"),
                (
                    pl.col("balance")
                    - pl.col("returns_cum").clip(lower_bound=0) * tax_rate
                ).alias("stock_equity"),
            ]
        )
    )
    df = apply_inflation(
        df,
        annual_inflation,
        [
            "balance",
            "contributions_cum",
            "returns_cum",
            "returns_after_tax",
            "stock_equity",
        ],
    )
    return df


@timer
def property_value_monthly(
    initial_price: float,
    annual_value_change: float,
    time_horizon_years: int,
    annual_inflation: float = 0.0,
) -> pl.DataFrame:
    if time_horizon_years < 0 or annual_value_change <= -1 or annual_inflation <= -1:
        raise ValueError("Years must be nonnegative and annual rates must exceed -100%")
    n_months = time_horizon_years * 12
    monthly_growth = (1 + annual_value_change) ** (1 / 12) - 1

    df = pl.DataFrame(
        {
            "month": pl.arange(0, n_months + 1, eager=True),
        }
    ).with_columns(
        [
            (pl.col("month") // 12).alias("year"),
            (initial_price * ((1 + monthly_growth) ** pl.col("month"))).alias(
                "property_value"
            ),
        ]
    )

    df = apply_inflation(df, annual_inflation, ["property_value"])
    return df


@timer
def mortgage_monthly(
    loan_amount: float,
    annual_interest_rate: float,
    loan_term_years: int,
    annual_inflation: float = 0.0,
    rentefradrag: bool = True,
    tax_deduction_rate: float = 0.22,
) -> pl.DataFrame:
    if loan_term_years < 1 or loan_amount < 0 or annual_interest_rate < 0:
        raise ValueError(
            "Loan term must be positive; loan amount and rate must be nonnegative"
        )
    if annual_inflation <= -1 or not 0 <= tax_deduction_rate <= 1:
        raise ValueError(
            "Inflation must exceed -100% and deduction rate must be in [0, 1]"
        )
    n_months = loan_term_years * 12
    r_monthly = annual_interest_rate / 12.0

    if loan_amount == 0.0:
        df = pl.DataFrame(
            {
                "month": pl.arange(0, n_months + 1, eager=True),
                "year": pl.arange(0, n_months + 1, eager=True) // 12,
                "loan_payment": 0.0,
                "interest": 0.0,
                "tax_deduction": 0.0,
                "net_cost": 0.0,
                "loan_balance": 0.0,
                "principal_cum": 0.0,
                "interest_cum": 0.0,
            }
        )
        return df

    if abs(r_monthly) < 1e-9:
        loan_payment = loan_amount / n_months
    else:
        loan_payment = (
            loan_amount
            * r_monthly
            * (1 + r_monthly) ** n_months
            / ((1 + r_monthly) ** n_months - 1)
        )

    balance = [float(loan_amount)]
    payments = [0.0]
    interest = [0.0]  # Interest paid each month
    tax_deductions = [0.0]  # Tax savings each month
    net_costs = [0.0]  # Net cost after tax savings
    principal_cum = [0.0]
    interest_cum = [0.0]

    for m in range(1, n_months + 1):
        interest_payment = balance[-1] * r_monthly if r_monthly > 0 else 0.0
        principal_payment = min(balance[-1], max(0.0, loan_payment - interest_payment))
        new_balance = max(0.0, balance[-1] - principal_payment)

        tax_deduction = interest_payment * tax_deduction_rate if rentefradrag else 0.0
        net_cost = (principal_payment + interest_payment) - tax_deduction

        balance.append(new_balance)
        payments.append(principal_payment + interest_payment)
        interest.append(interest_payment)
        tax_deductions.append(tax_deduction)
        net_costs.append(net_cost)
        principal_cum.append(principal_cum[-1] + principal_payment)
        interest_cum.append(interest_cum[-1] + interest_payment)

    df = pl.DataFrame(
        {
            "month": list(range(n_months + 1)),
            "year": [m // 12 for m in range(n_months + 1)],
            "loan_payment": payments,
            "interest": interest,
            "tax_deduction": tax_deductions,
            "net_cost": net_costs,  # What it actually costs you
            "loan_balance": balance,
            "principal_cum": principal_cum,
            "interest_cum": interest_cum,
        },
        schema={
            "month": pl.Int64,
            "year": pl.Int64,
            "loan_payment": pl.Float64,
            "interest": pl.Float64,
            "tax_deduction": pl.Float64,
            "net_cost": pl.Float64,
            "loan_balance": pl.Float64,
            "principal_cum": pl.Float64,
            "interest_cum": pl.Float64,
        },
    )

    df = apply_inflation(
        df,
        annual_inflation,
        [
            "loan_payment",
            "interest",
            "tax_deduction",
            "net_cost",
            "loan_balance",
            "principal_cum",
            "interest_cum",
        ],
    )

    return df


@timer
def property_equity_over_time(
    initial_price: float,
    annual_value_change: float,
    loan_amount: float,
    annual_interest_rate: float,
    loan_term_years: int,
    time_horizon_years: int,
    annual_inflation: float = 0.0,
    rentefradrag: bool = True,
) -> pl.DataFrame:
    # get monthly house values and mortgage schedule
    property_df = property_value_monthly(
        initial_price, annual_value_change, time_horizon_years, annual_inflation
    )
    mortgage_df = mortgage_monthly(
        loan_amount,
        annual_interest_rate,
        loan_term_years,
        annual_inflation,
        rentefradrag=rentefradrag,
    )

    # join on month
    df = property_df.join(mortgage_df, on=["month", "year"], how="left")

    df = df.with_columns(
        [
            pl.col("loan_payment").fill_null(0.0),
            pl.col("interest").fill_null(0.0),
            pl.col("tax_deduction").fill_null(0.0),
            pl.col("net_cost").fill_null(0.0),
            pl.col("loan_balance").fill_null(0.0),
            pl.col("principal_cum").fill_null(strategy="forward"),
            pl.col("interest_cum").fill_null(strategy="forward"),
        ]
    )
    # compute equity
    df = df.with_columns(
        [
            (pl.col("property_value") - pl.col("loan_balance")).alias(
                "property_equity"
            ),
        ]
    )

    return df


@timer
def combined_property_and_stocks(
    property_price: float,
    annual_property_appreciation: float,
    loan_amount: float,
    annual_interest_rate: float,
    loan_term_years: int,
    initial_stock_investment: float,
    monthly_stock_investment: float,
    annual_stock_return: float,
    time_horizon_years: int,
    annual_inflation: float = 0.0,
    rentefradrag: bool = True,
) -> pl.DataFrame:
    """
    Combines house equity growth with stock investment returns.
    Returns a DataFrame with both house equity and stock portfolio values.
    """
    # Get house equity over time
    property_df = property_equity_over_time(
        property_price,
        annual_property_appreciation,
        loan_amount,
        annual_interest_rate,
        loan_term_years,
        time_horizon_years,
        annual_inflation,
        rentefradrag=rentefradrag,
    )

    # Get stock investment over time
    stock_df = stock_investment_monthly(
        initial_investment=initial_stock_investment,
        monthly_contribution=monthly_stock_investment,
        annual_return=annual_stock_return,
        years=time_horizon_years,
        annual_inflation=annual_inflation,
    )

    # Combine the data
    combined_df = property_df.join(stock_df, on=["month", "year"], how="left")

    # Rename stock columns to avoid confusion
    combined_df = combined_df.rename(
        {
            "balance": "stock_balance",
            "contributions_cum": "stock_buy_price",
            "returns_cum": "stock_returns",
        }
    )

    # Calculate total net worth
    combined_df = combined_df.with_columns(
        (pl.col("property_equity") + pl.col("stock_equity")).alias("total_net_worth"),
    )

    return combined_df
