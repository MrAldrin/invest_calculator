# Investment calculator

Exploratory Norwegian property, mortgage and stock projections. The primary source UI is a shared-budget mortgage prepayment versus investment decision dashboard. Its outputs are illustrative scenarios, not personal financial, investment, mortgage or tax advice. See [HOUSING_DASHBOARD_PLAN.md](HOUSING_DASHBOARD_PLAN.md) for its contract, assumptions and outstanding human release reviews. [PROJECT_REVIEW.md](PROJECT_REVIEW.md) is an earlier audit snapshot, not the current implementation status.

## Run the primary dashboard

Install [uv](https://docs.astral.sh/uv/), then from the repository root:

```sh
uv sync
uv run streamlit run apps/streamlit/dashboard_compare.py
```

This is the primary source dashboard. The other Streamlit and marimo apps are exploratory projections:

```sh
uv run streamlit run apps/streamlit/dashboard_property.py
uv run streamlit run apps/streamlit/dashboard_investment.py
uv run marimo run apps/marimo/marimo_dashboard.py
uv run marimo run apps/marimo/dashboard_stock_investement.py
```

`docs/` is an independent, stale generated static export of a stock-investment notebook. It is **not** the housing/mortgage decision dashboard, is not built from the Streamlit dashboard, and does not update when the Python source changes. Do not treat it as the current dashboard or claim that it mirrors the dashboard.

## Dashboard comparison and assumptions

The dashboard compares three allocations of the same initial lump sum and monthly after-tax cash budget: pay down mortgage principal, invest, or split between them. Each uses a common starting home and equity, retained cash, starting portfolio, mortgage terms, horizon and return/tax assumptions. The home value is held constant at current equity plus the mortgage balance. Unallocated cash stays as cash; the model does not give it a return.

The monthly budget includes the contractual mortgage installment. Interest is calculated on the opening loan balance, then the contractual installment is paid. The installment is not reduced by the tax-credit assumption. If both interest-credit controls are enabled, the assumed credit (interest multiplied by the configured rate) is counted in that month's cash budget. Available cash after the scheduled payment is the monthly budget minus the installment plus the modeled credit. The selected split allocates that remainder between extra principal and investment; extra payments are capped at payoff and any excess goes to investment. Once the loan is paid off, the full budget is invested. Existing investments earn the monthly return before end-of-month contributions are added.

The UI's editable defaults of 22% for the illustrative interest credit and 30% for positive stock-gain tax are **not verified current Norwegian tax rules or advice**. Interest relief applies only when enabled and assumed usable. Positive portfolio gains are taxed as a hypothetical liquidation at the selected horizon for result cards; each chart point instead shows hypothetical liquidation at that month. No tax is actually charged in the monthly cash ledger, and losses do not produce a modeled refund. The existing portfolio's cost basis defaults to its current value. Inflation changes real-value displays only, not nominal cash flows or the monthly budget. Mortgage rates are nominal annual rates divided by 12; annual investment returns are treated as effective annual returns and converted to monthly compounding.

The base comparison does not model employer loans or benefits, real-estate appreciation, maintenance, transaction/fund fees, or an assessment of whether the stated emergency reserve is adequate. The reserve check only reports the selected floor and rejects a lump sum that would breach it. Low/base/high return, one-month drawdown and mortgage rate-shock cases are sensitivities, not probability forecasts. Review tax treatment, household liquidity, product costs and investment risks with qualified people before acting.

## Checks

Run the unit tests and Streamlit AppTest smoke/input-validation tests:

```sh
uv run python -m unittest discover -s tests -v
uv run ruff check .
uv run marimo check apps/marimo/marimo_dashboard.py apps/marimo/dashboard_stock_investement.py
```

The dashboard smoke tests use Streamlit AppTest; they are not a live-browser, mobile or desktop usability verification. No browser verification is claimed.

## Task tracking

See [TASK_TRACKING.md](TASK_TRACKING.md) for the migrated human-review agenda and explicit primary-store routing after Lead activation. `BACKLOG.md` is then a routing pointer, not a second queue. Tracking status does not imply review completion, approval, or release permission.
