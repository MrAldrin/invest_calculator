"""Pure-Python monthly model for comparing mortgage prepayment and investing.

The model holds the home and starting assets common across strategies. A
strategy allocates one initial lump sum and the monthly cash left after the
contractual payment (net of any usable monthly interest-relief credit). Monthly
investment contributions are made at month-end. Gain tax is shown only as a
hypothetical horizon liquidation amount; it is not charged to the ledger.
"""

from __future__ import annotations

from dataclasses import dataclass
import math


_EPSILON = 1e-9


def _finite_nonnegative(name: str, value: float) -> None:
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be finite and nonnegative")


def _monthly_payment(principal: float, annual_rate: float, months: int) -> float:
    """Return a level monthly payment for a nominal annual rate."""
    if principal <= 0:
        return 0.0
    if months <= 0:
        raise ValueError("months must be positive when a loan balance remains")
    monthly_rate = annual_rate / 12.0
    if monthly_rate == 0:
        return principal / months
    payment = principal * monthly_rate / (
        1.0 - (1.0 + monthly_rate) ** -months
    )
    if not math.isfinite(payment):
        raise ValueError("loan inputs produce a non-finite contractual payment")
    return payment


def _monthly_rate_from_annual(annual_rate: float) -> float:
    """Convert an effective annual investment return to its monthly equivalent."""
    try:
        rate = math.expm1(math.log1p(annual_rate) / 12.0)
    except (OverflowError, ValueError) as exc:
        raise ValueError("annual_investment_return must be greater than -100%") from exc
    if not math.isfinite(rate):
        raise ValueError("annual_investment_return produces a non-finite monthly rate")
    return rate


@dataclass(frozen=True)
class DecisionInputs:
    """Shared starting position and assumptions for one or more allocations.

    ``initial_cash`` is the available cash before allocating ``initial_lump_sum``;
    the unallocated remainder stays in cash throughout the projection. The
    emergency reserve is a required minimum remainder. An existing portfolio's
    cost basis defaults to its current value if no basis is supplied.

    ``monthly_returns`` contains one total return per projected month and
    overrides the annual investment return. ``monthly_interest_rates`` contains
    one nominal annual mortgage rate per projected month. When supplied, the
    contractual installment is re-amortized each month over the remaining
    contractual term, modeling an explicit variable-rate sensitivity. Without
    it, the original level installment is maintained and extra payments shorten
    the payoff time.
    """

    home_value: float
    loan_balance: float
    initial_cash: float
    initial_lump_sum: float
    monthly_budget: float
    annual_interest_rate: float
    loan_term_months: int
    horizon_months: int
    annual_investment_return: float
    starting_portfolio: float = 0.0
    starting_portfolio_cost_basis: float | None = None
    emergency_reserve: float = 0.0
    interest_relief_enabled: bool = False
    interest_relief_usable: bool = False
    interest_relief_rate: float = 0.0
    stock_gain_tax_rate: float = 0.0
    annual_inflation: float = 0.0
    monthly_returns: tuple[float, ...] | None = None
    monthly_interest_rates: tuple[float, ...] | None = None

    def __post_init__(self) -> None:
        amount_fields = (
            "home_value",
            "loan_balance",
            "initial_cash",
            "initial_lump_sum",
            "monthly_budget",
            "starting_portfolio",
            "emergency_reserve",
        )
        for name in amount_fields:
            _finite_nonnegative(name, getattr(self, name))

        if self.starting_portfolio_cost_basis is not None:
            _finite_nonnegative(
                "starting_portfolio_cost_basis", self.starting_portfolio_cost_basis
            )

        if type(self.loan_term_months) is not int or self.loan_term_months < 1:
            raise ValueError("loan_term_months must be a positive integer")
        if type(self.horizon_months) is not int or self.horizon_months < 0:
            raise ValueError("horizon_months must be a nonnegative integer")

        if not math.isfinite(self.annual_interest_rate) or self.annual_interest_rate < 0:
            raise ValueError("annual_interest_rate must be finite and nonnegative")
        if (
            not math.isfinite(self.annual_investment_return)
            or self.annual_investment_return <= -1
        ):
            raise ValueError("annual_investment_return must be finite and greater than -1")
        if not math.isfinite(self.annual_inflation) or self.annual_inflation <= -1:
            raise ValueError("annual_inflation must be finite and greater than -1")
        for name in ("interest_relief_rate", "stock_gain_tax_rate"):
            value = getattr(self, name)
            if not math.isfinite(value) or not 0 <= value <= 1:
                raise ValueError(f"{name} must be finite and in [0, 1]")
        if type(self.interest_relief_enabled) is not bool or type(
            self.interest_relief_usable
        ) is not bool:
            raise ValueError("interest-relief flags must be booleans")

        if self.emergency_reserve > self.initial_cash:
            raise ValueError("emergency_reserve cannot exceed initial_cash")
        if self.initial_lump_sum > self.initial_cash - self.emergency_reserve:
            raise ValueError(
                "initial_lump_sum must leave the required emergency reserve in cash"
            )

        for name, values, lower_bound in (
            ("monthly_returns", self.monthly_returns, -1.0),
            ("monthly_interest_rates", self.monthly_interest_rates, 0.0),
        ):
            if values is None:
                continue
            if len(values) != self.horizon_months:
                raise ValueError(
                    f"{name} must contain exactly horizon_months entries"
                )
            if any(not math.isfinite(value) or value < lower_bound for value in values):
                if name == "monthly_returns":
                    raise ValueError("monthly_returns must be finite and at least -1")
                raise ValueError(
                    "monthly_interest_rates must be finite and nonnegative"
                )

        # Reject a starting budget that cannot meet the original loan's
        # contractual payments, rather than allowing a negative amortization.
        self._validate_baseline_budget()

    @property
    def effective_interest_relief_rate(self) -> float:
        """Return the modeled credit rate only when relief is enabled and usable."""
        if self.interest_relief_enabled and self.interest_relief_usable:
            return self.interest_relief_rate
        return 0.0

    def _validate_baseline_budget(self) -> None:
        if self.horizon_months == 0 or self.loan_balance == 0:
            return

        balance = self.loan_balance
        fixed_payment = _monthly_payment(
            balance, self.annual_interest_rate, self.loan_term_months
        )
        relief_rate = self.effective_interest_relief_rate
        months_to_check = min(self.horizon_months, self.loan_term_months)

        for month in range(1, months_to_check + 1):
            annual_rate = (
                self.monthly_interest_rates[month - 1]
                if self.monthly_interest_rates is not None
                else self.annual_interest_rate
            )
            if self.monthly_interest_rates is None:
                contractual_payment = fixed_payment
            else:
                contractual_payment = _monthly_payment(
                    balance, annual_rate, self.loan_term_months - month + 1
                )
            interest = balance * annual_rate / 12.0
            due = balance + interest
            scheduled = min(contractual_payment, due)
            net_due = scheduled - interest * relief_rate
            if any(not math.isfinite(value) for value in (interest, due, scheduled, net_due)):
                raise ValueError("loan inputs produce a non-finite monthly payment")
            if self.monthly_budget + _EPSILON < net_due:
                raise ValueError(
                    "monthly_budget cannot cover the baseline contractual payment "
                    f"in month {month}"
                )
            balance = max(0.0, due - scheduled)
            if balance <= _EPSILON:
                balance = 0.0


@dataclass(frozen=True)
class MonthlyLedger:
    """Nominal monthly cash-flow and wealth ledger row; month zero is initial state."""

    month: int
    cash_assets: float
    loan_balance: float
    interest: float
    interest_relief_credit: float
    contractual_payment: float
    extra_payment: float
    gross_payment: float
    investment_contribution: float
    net_budget_spent: float
    portfolio_gross: float
    portfolio_cost_basis: float
    taxable_gain: float
    hypothetical_liquidation_tax: float
    nominal_wealth_gross: float
    nominal_wealth_after_tax: float
    real_wealth_gross: float
    real_wealth_after_tax: float
    initial_lump_to_debt: float
    initial_lump_to_portfolio: float


@dataclass(frozen=True)
class DecisionResult:
    """A simulated allocation and its month-zero-through-horizon ledger."""

    paydown_fraction: float
    ledger: tuple[MonthlyLedger, ...]

    @property
    def final(self) -> MonthlyLedger:
        """Return the horizon row."""
        return self.ledger[-1]


def simulate_strategy(
    inputs: DecisionInputs,
    paydown_fraction: float,
) -> DecisionResult:
    """Simulate an allocation of the shared lump sum and monthly budget.

    ``paydown_fraction`` is the share of the lump sum and of monthly cash left
    after the contractual payment that is directed to extra principal. The
    remainder is invested. Extra debt payments are capped at payoff; any capped
    cash is invested instead, and all monthly cash is invested after payoff.
    """
    if not math.isfinite(paydown_fraction) or not 0 <= paydown_fraction <= 1:
        raise ValueError("paydown_fraction must be finite and in [0, 1]")

    balance = inputs.loan_balance
    requested_initial_paydown = inputs.initial_lump_sum * paydown_fraction
    initial_lump_to_debt = min(balance, requested_initial_paydown)
    balance = max(0.0, balance - initial_lump_to_debt)
    if balance <= _EPSILON:
        balance = 0.0
    initial_lump_to_portfolio = inputs.initial_lump_sum - initial_lump_to_debt

    portfolio = inputs.starting_portfolio + initial_lump_to_portfolio
    portfolio_basis = (
        inputs.starting_portfolio
        if inputs.starting_portfolio_cost_basis is None
        else inputs.starting_portfolio_cost_basis
    ) + initial_lump_to_portfolio
    cash_assets = inputs.initial_cash - inputs.initial_lump_sum
    fixed_payment = _monthly_payment(
        inputs.loan_balance, inputs.annual_interest_rate, inputs.loan_term_months
    )
    relief_rate = inputs.effective_interest_relief_rate
    rows: list[MonthlyLedger] = []

    def make_row(
        month: int,
        *,
        interest: float = 0.0,
        credit: float = 0.0,
        contractual_payment: float = 0.0,
        extra_payment: float = 0.0,
        gross_payment: float = 0.0,
        contribution: float = 0.0,
        net_budget_spent: float = 0.0,
        initial_debt: float = 0.0,
        initial_portfolio: float = 0.0,
    ) -> MonthlyLedger:
        taxable_gain = max(0.0, portfolio - portfolio_basis)
        liquidation_tax = taxable_gain * inputs.stock_gain_tax_rate
        nominal_wealth_gross = inputs.home_value + cash_assets + portfolio - balance
        nominal_wealth_after_tax = nominal_wealth_gross - liquidation_tax
        try:
            inflation_factor = (1.0 + inputs.annual_inflation) ** (month / 12.0)
        except OverflowError as exc:
            raise ValueError("annual_inflation produces a non-finite display factor") from exc
        output_values = (
            taxable_gain,
            liquidation_tax,
            nominal_wealth_gross,
            nominal_wealth_after_tax,
            inflation_factor,
        )
        if any(not math.isfinite(value) for value in output_values):
            raise ValueError(f"scenario produces a non-finite ledger value in month {month}")
        return MonthlyLedger(
            month=month,
            cash_assets=cash_assets,
            loan_balance=balance,
            interest=interest,
            interest_relief_credit=credit,
            contractual_payment=contractual_payment,
            extra_payment=extra_payment,
            gross_payment=gross_payment,
            investment_contribution=contribution,
            net_budget_spent=net_budget_spent,
            portfolio_gross=portfolio,
            portfolio_cost_basis=portfolio_basis,
            taxable_gain=taxable_gain,
            hypothetical_liquidation_tax=liquidation_tax,
            nominal_wealth_gross=nominal_wealth_gross,
            nominal_wealth_after_tax=nominal_wealth_after_tax,
            real_wealth_gross=nominal_wealth_gross / inflation_factor,
            real_wealth_after_tax=nominal_wealth_after_tax / inflation_factor,
            initial_lump_to_debt=initial_debt,
            initial_lump_to_portfolio=initial_portfolio,
        )

    rows.append(
        make_row(
            0,
            initial_debt=initial_lump_to_debt,
            initial_portfolio=initial_lump_to_portfolio,
        )
    )

    annual_return_monthly = _monthly_rate_from_annual(
        inputs.annual_investment_return
    )
    for month in range(1, inputs.horizon_months + 1):
        annual_rate = (
            inputs.monthly_interest_rates[month - 1]
            if inputs.monthly_interest_rates is not None
            else inputs.annual_interest_rate
        )
        interest = balance * annual_rate / 12.0
        if not math.isfinite(interest):
            raise ValueError(f"loan inputs produce non-finite interest in month {month}")

        if balance == 0:
            contractual_payment = 0.0
        elif inputs.monthly_interest_rates is None:
            contractual_payment = fixed_payment
        else:
            contractual_payment = _monthly_payment(
                balance,
                annual_rate,
                max(1, inputs.loan_term_months - month + 1),
            )

        total_due = balance + interest
        contractual_payment = min(contractual_payment, total_due)
        credit = interest * relief_rate
        required_net_cash = contractual_payment - credit
        available = inputs.monthly_budget - required_net_cash
        if available < -_EPSILON:
            raise ValueError(
                "monthly_budget cannot cover this strategy's contractual payment "
                f"in month {month}"
            )
        available = max(0.0, available)

        balance_after_contract = max(0.0, total_due - contractual_payment)
        requested_extra = available * paydown_fraction
        extra_payment = min(balance_after_contract, requested_extra)
        contribution = available - extra_payment
        gross_payment = contractual_payment + extra_payment
        balance = max(0.0, balance_after_contract - extra_payment)
        if balance <= _EPSILON:
            balance = 0.0
        net_budget_spent = gross_payment + contribution - credit

        monthly_return = (
            inputs.monthly_returns[month - 1]
            if inputs.monthly_returns is not None
            else annual_return_monthly
        )
        portfolio = portfolio * (1.0 + monthly_return) + contribution
        portfolio_basis += contribution

        values = (
            portfolio,
            portfolio_basis,
            gross_payment,
            contribution,
            net_budget_spent,
        )
        if any(not math.isfinite(value) for value in values):
            raise ValueError(f"scenario produces a non-finite value in month {month}")
        rows.append(
            make_row(
                month,
                interest=interest,
                credit=credit,
                contractual_payment=contractual_payment,
                extra_payment=extra_payment,
                gross_payment=gross_payment,
                contribution=contribution,
                net_budget_spent=net_budget_spent,
            )
        )

    return DecisionResult(paydown_fraction, tuple(rows))
