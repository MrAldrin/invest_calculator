# Task tracking

## Queue and source boundaries

The four human-review responsibilities were migrated from `BACKLOG.md` into an isolated native Beads store. After Lead activation, the primary native store is the sole queue and `BACKLOG.md` is a routing pointer, not a second queue. This guide is not proof of activation. Use the migration closeout for activation evidence and read Beads for current task status.

The following table is the **import snapshot dated 2026-11-06**, not a live queue. P2 is the migration default, not an explicit priority in the source. Preserve source wording and order:

| ID | Imported status | Migration priority | Imported assignee | Responsibility |
| --- | --- | --- | --- | --- |
| `ic-6qr` | open | P2 | unassigned | Owner: approve or revise the shared after-tax monthly budget, monthly interest-credit timing, model defaults, and whether excluding employer loans is acceptable. |
| `ic-sl8` | open | P2 | unassigned | Qualified Norwegian tax/financial reviewer: verify the applicable tax year, actual interest relief eligibility and timing, share-gain treatment, and any employer-loan rules before claims or recommendations are made. |
| `ic-wfn` | open | P2 | unassigned | Owner/users: check desktop and mobile usability, accessibility, household liquidity and investment-risk wording; perform live-browser testing (the earlier headless Chrome smoke attempt did not complete). |
| `ic-kun` | open | P2 | unassigned | Record findings and sign-off or return required changes to implementation and automated review. Publishing/deployment requires separate authorization; `docs/` is not the housing dashboard. |

Native `open` means that a human-review responsibility is available. It does not mean agent execution authority, completed testing, human approval, qualified financial certification or release permission. Human responsibility alone does not mean blocked. No parent or dependency edges were imported. Do not infer edges from this table or revive historical priorities.

## Canonical store and workspace routing

The canonical location is `/home/hsa/projects/invest_calculator/.beads`. Use it only after Lead activation. Within this checkout and its `jj` workspaces, always set `BEADS_DIR` explicitly, use `-C` for the primary checkout and use `--sandbox`. First run `where` and manually verify the intended path. `manualwhere` is a check, not a CLI flag.

The following are shell-independent invocation specifications, not commands to run before activation:

- Process environment: `BEADS_DIR=/home/hsa/projects/invest_calculator/.beads`, `NO_COLOR=1`.
- Route check: `bd --sandbox -C /home/hsa/projects/invest_calculator --readonly where --json`.
- Current records: `bd --sandbox -C /home/hsa/projects/invest_calculator --readonly list --all --limit 0 --json`.

Do not create competing stores in these workspaces. Native data and the root gate are ignored. A clone or code push does **not** contain or restore the database. An independent clone needs its own authorized local restored store and explicit routing to that clone's primary path. It must not retain an override to this machine's old primary path.

## Private child startup

Before starting Pi or a private-source child session, set process umask `077` and set both private roots:

- `PI_SUBAGENTS_TEMP_ROOT=/home/hsa/.local/share/beads-migration-runtimes/invest_calculator/runtime`
- `TMPDIR=/home/hsa/.local/share/beads-migration-runtimes/invest_calculator/tmp`

Before private child source reads, run the loaded subagent doctor and a fresh synthetic no-tools canary. Verify the effective model/reasoning, observed zero tool calls and terminal process. Audit owned UID1000, no symlinks, directories0700/files0600, private ancestry and Pi artifacts. A private session directory alone is not sufficient. Do not install tools or change profiles/global configuration to pass these checks. Preserve private sources and evidence outside the repository under the project runtime root.

## Local settings and setup limits

Preseed owned local YAML before first initialization. Verify effective settings read-only: `dolt.local-only: true`, `dolt.auto-push: false`, `backup.enabled: false`, `backup.git-push: false`, `export.auto: false`, and `export.git-add: false`. Do not configure task remotes. Use process-only `NO_COLOR=1` for complete stable Dolt logs.

Effective metrics are OFF on this machine, with global configuration provenance. The owned local YAML contains `metrics.disabled: true`, but this alone is not portable privacy assurance. Never use a config setter for `metrics.disabled`: it writes global configuration. No global configuration change is authorized.

The migration's first initialization used unrecognized `local-only` and `export.auto-stage` keys and an incorrect `sync.auto-push` key. Do not claim all guards were effective from first initialization. Preserve the exact correction receipts and observed empty-remotes evidence. Those observations do not prove absolute absence of outside actions.

## Native backup and recovery

The operational full native backup is `/home/hsa/.local/share/beads-backups/invest_calculator/native`. JSONL is an interchange export, **not** recovery. With explicit primary routing and environment as above, the native verbs are:

- `backup init /home/hsa/.local/share/beads-backups/invest_calculator/native` to configure the local destination.
- `backup sync` to write a full native backup.
- `backup status` to inspect backup state.
- `backup restore /home/hsa/.local/share/beads-backups/invest_calculator/native` only in a **new**, separately initialized, verified-empty private restore store, never the active primary.

For a new restore, use its own explicit `BEADS_DIR` from the first initialization, no `-C` until initialized, and `init --non-interactive --skip-hooks --skip-agents --prefix ic`. Then use its initialized `-C` path, manually verify `where`, and verify count zero before an authorized native restore. The CLI can require `--force` even for that initialized empty store; never use it against a live or nonempty store. Do not overwrite existing recovery evidence or remove locks/indexes.

Compare full fields, metadata, all views, graph, unlimited histories/events, journal/provenance, all relevant tables and complete recorded Dolt log. Same-machine recovery is not an off-machine guarantee. An empty disabled journal is not independent mutation evidence. Retain sources, raw reviews, failed receipts and backups outside removable workspaces.

## Documentation and authority

Source status and old test/review claims are protected snapshots, not checks rerun by this migration. `PROJECT_REVIEW.md` is historical, not the current queue. `docs/` is a stale generated stock-notebook export, not the housing dashboard or its source; do not edit it for tracking work.

Keep the root layout. The actual backlog pointer edit is Lead-only during the stopped-writer handoff. Tracking does not authorize queued human reviews, product changes, financial advice, tax certification, source-model choices, installation, release, publishing or deployment.
