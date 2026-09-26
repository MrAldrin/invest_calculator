# Project review: loan repayment vs investing

## Purpose and verdict

The useful question is: **Given the same starting assets and the same monthly cash budget, should I make extra loan payments, invest the surplus, or split it?** Include the actual loan rate (including any employer benefit), taxes, and an explicit investment horizon. The existing apps forecast property and stock balances, but **do not yet answer that question reliably**. Treat all projections as illustrations, **not personal financial advice**.

The code now handles zero-return/zero-interest inputs, fixes a double application of the interest deduction in the A/B dashboards, repairs broken Streamlit entry points, and removes missing marimo layout-file dependencies. A proposed comparison engine was **not shipped**: implementing a fair budget-and-tax treatment needs design and validation first. `docs/index.html` is a separate prebuilt stock notebook and has **not** been rebuilt; it may still contain the old zero-return bug.

## Most important findings

| Priority | Finding / effect | Recommended action | Effort | Risk |
| --- | --- | --- | --- | --- |
| P0 | The original A/B screens reduced the nominal interest rate by 22% **before** calculating payments, then deducted 22% of interest again in `mortgage_monthly`. Payments, amortization, and net costs were understated. | Use the contractual rate for amortization; calculate the interest tax saving separately. **Fixed** in both comparison apps. | Small | Low after formula tests |
| P0 | A/B scenarios can begin with different property equity and stock assets, and incur different monthly payments. Comparing their final net worth is not an apples-to-apples recommendation. | Introduce one shared initial cash allocation and fixed monthly out-of-pocket budget across strategies. Account for any surplus after payoff. | Large | High: financial assumptions |
| P0 | The maintenance-cost slider in both A/B apps changes displayed monthly cost but **not** projected net worth; it can mislead users into assuming it was modeled. | Either remove it or explicitly label it a cash-flow display only until modeled. | Small | Low |
| P1 | Zero return generated `NaN` stock balances; zero interest crashed the mortgage; 0% is allowed by existing sliders. | Handle the zero-rate limits and test them. **Fixed** in shared code; the stock marimo source was also fixed (deployed HTML remains stale). | Small | Low |
| P1 | Before this review the property Streamlit app used an invalid import and nonexistent column names; investment app had a syntax error. Local marimo export required ignored layout files. | Fix imports, fields, chart, and remove stale layout paths. **Fixed** for source apps. | Small | Low |
| P1 | Hard-coded `0.22` interest deduction and `0.3784` stock gains tax have no year or jurisdiction labels; stock tax ignores share-account tax deferral, shielding allowances, and timing. | Document defaults, expose configurable tax rates, and show gross and *estimated hypothetical liquidation* wealth separately. Do not present assumed investment returns as guaranteed. | Medium | Medium/high |
| P1 | No employer-loan/discount input exists. An employee rate can also have taxable fringe-benefit and employment-risk implications; reducing a commercial rate by a discount alone may be wrong. | Add separate bank and employer options, fees, effective loan rates, tax-on-benefit rules when relevant, and a losing-the-benefit scenario. Verify current local rules with a qualified source/adviser. | Large | High |
| P2 | No accounting for purchase/sale fees, fund fees, unexpected repairs, risk tolerance, liquidity, or emergency reserve. | Add optional costs and a safety-buffer constraint, keeping assumptions visible. | Medium | Medium |
| P2 | `src/utils.py` and the WASM notebook duplicate the stock model; published assets in `docs/` are generated output, not automatically updated by edits to Python. | Choose a single reproducible build path; share code where possible, and add a deploy check that rebuilds and smoke-tests the published site. | Medium | Medium |
| P2 | Empty README, placeholder app, and unclear launch commands make onboarding hard. | README now provides a quickstart and the placeholder labels itself; decide which UI is primary and archive experimental apps. | Small | Low |

## Recommended product design (proposed, **not implemented**)

1. **Single decision form:** starting loan balance, contractual nominal annual rate, remaining term, available lump sum, *additional* monthly cash, market vs employer loan offer, expected stock return range, horizon, inflation, tax assumptions. Optional property value is held identical across strategies when only the debt allocation differs; it cancels from the comparison.
2. **Common cash ledger per month:** initial lump sum allocated once; each strategy uses the **same after-tax out-of-pocket budget**. Compute interest on opening debt; contractual payment and extra repayment cannot exceed payoff; show gross payment, interest tax benefit and actual net cash used. Invest any unspent cash after payoff, including freed contractual payment. Keep tax benefit timing (annual refund vs monthly adjustment) explicit.
3. **Choices:** (A) pay down the loan, (B) invest, (C) configurable split; optionally (D) switch loan provider. Show payoff month, debt balance, liquid investments (gross and hypothetical after-tax), after-tax interest paid, contributions, and **wealth difference** at user-selected horizon. Treat return, rate and fee assumptions as uncertain; do not label a scenario universally “optimal.”
4. **Validation and risk:** compare low/base/high returns and a market drawdown, interest-rate increase and lost employer perk. Provide an emergency-fund threshold and indicate that the loan saving is predictable whereas stock returns are not. A break-even return should be found by simulation under the same cash ledger and tax timing, not by a single annual-rate division.
5. **Architecture:** one tested pure-Python monthly simulation function taking validated input models and producing a consistent monthly ledger; UI adapters for one primary framework (Streamlit *or* marimo). Keep deployment separate; browser/WASM has a different dependency/runtime story from local Python.

## UI and rendering ideas

- Above the fold: a question-oriented title, concise assumptions panel, **one large result card** showing difference at horizon and a caution label (“scenario projection”), alongside payoff date and starting/monthly cash parity checks.
- Use a cash-flow breakdown and a debt/portfolio/net-worth chart with currency and units. Plot A/B lines by default; the existing comparison charts hide both A/B in the legend and display only the difference. Keep year labels on a genuinely yearly axis or label the x-axis “month.”
- Display amounts as full localized currency in tooltips and tables; use rounded `millify` only for headline cards. Mark real (inflation-adjusted) vs nominal amounts prominently; explicitly state that unchanged nominal contributions are assumed.
- On mobile, use stacked scenario cards and collapse detailed tables; add input validation before calculation (e.g., initial debt above property price if not intentional).

## Verification performed (source code only)

- `uv run python -m unittest discover -s tests -v` — regression checks for zero interest/return, tax deduction, payoff, integration.
- `uv run ruff check .` — lint.
- `uv run marimo check` for the notebooks; HTML export of both non-placeholder notebooks completed after removing unavailable layout files. The stock export warns that `micropip` is intended for WASM; browser interactions were **not** tested.
- Streamlit `AppTest` smoke runs for all three source dashboards completed without exceptions. No live browser or employer-benefit/tax-rule verification was performed.

Next step: agree the **single primary UI**, tax jurisdiction/year and intended employer-loan rules, then implement the shared cash-flow ledger with invariant tests (equal initial wealth and monthly net cash, no negative debt, conservation of cash) before making a recommendation UI.
