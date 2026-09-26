# Backlog

## Next task — Human review of housing dashboard

**Status:** Ready for human review; not approved for release. Review `apps/streamlit/dashboard_compare.py` against [the implementation plan](HOUSING_DASHBOARD_PLAN.md) and the running UI (`uv run streamlit run apps/streamlit/dashboard_compare.py`).

- [ ] Owner: approve or revise the shared after-tax monthly budget, monthly interest-credit timing, model defaults, and whether excluding employer loans is acceptable.
- [ ] Qualified Norwegian tax/financial reviewer: verify the applicable tax year, actual interest relief eligibility and timing, share-gain treatment, and any employer-loan rules before claims or recommendations are made.
- [ ] Owner/users: check desktop and mobile usability, accessibility, household liquidity and investment-risk wording; perform live-browser testing (the earlier headless Chrome smoke attempt did not complete).
- [ ] Record findings and sign-off or return required changes to implementation and automated review. Publishing/deployment requires separate authorization; `docs/` is not the housing dashboard.
