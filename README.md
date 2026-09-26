# Investment calculator

Exploratory Norwegian property, mortgage and stock projections. **These dashboards are not yet a fair pay-down-your-loan vs invest decision tool.** See [PROJECT_REVIEW.md](PROJECT_REVIEW.md) for the audit, limitations and roadmap.

## Run locally

Install [uv](https://docs.astral.sh/uv/), then from the repository root:

```sh
uv sync
uv run streamlit run apps/streamlit/dashboard_compare.py
# or
uv run marimo run apps/marimo/marimo_dashboard.py
```

Other exploratory apps: `apps/streamlit/dashboard_property.py`, `apps/streamlit/dashboard_investment.py`, `apps/marimo/dashboard_stock_investement.py`. The published `docs/` HTML is a separate static build, not the current source.

Run checks:

```sh
uv run python -m unittest discover -s tests -v
uv run ruff check .
uv run marimo check apps/marimo/marimo_dashboard.py apps/marimo/dashboard_stock_investement.py
```

Percentages entered in the UI are converted to decimals in the model. Mortgage rates are contractual nominal annual rates divided by 12; stock and property growth rates are effective annual returns converted to monthly compounding. The 22% interest deduction and 37.84% stock-gain tax are **model assumptions**, not verified current tax advice.
