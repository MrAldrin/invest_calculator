# Local Beads migration — 2026-11-06

## Result

The local unfinished human-review queue was migrated and activated at `/home/hsa/projects/invest_calculator/.beads`. This is the sole native store for this checkout and its jj workspaces. `BACKLOG.md` is a routing pointer. See [TASK_TRACKING.md](../TASK_TRACKING.md) for operating boundaries and explicit store routing.

Four ordinary tasks were imported in source order:

| ID | Imported responsibility | Import state |
| --- | --- | --- |
| `ic-6qr` | Owner assumptions and scope review | open / P2 / unassigned |
| `ic-sl8` | Qualified Norwegian tax/financial review | open / P2 / unassigned |
| `ic-wfn` | Owner/user usability, accessibility, liquidity, risk and live-browser review | open / P2 / unassigned |
| `ic-kun` | Record findings/sign-off or return required changes | open / P2 / unassigned |

This table is an import snapshot, not a live queue. P2 was the migration default, not a source priority. No parent, dependency edges or human claims were added. Exact source wording, order, release predicates and hashes are retained in record metadata and protected source snapshots. Historical `PROJECT_REVIEW.md` findings were not revived as new tasks. README and implementation-plan changes were routing additions; their earlier bytes were preserved. Generated `docs/`, product code, tests and configuration were not changed for product work.

Native `open` means a human-review responsibility is available. It is not agent execution authority, human approval, completed testing, financial certification or release permission. Source readiness/test/status claims are protected snapshots only. The earlier incomplete browser attempt remains unverified. Publishing and deployment require separate authorization.

## Reviewed changes and evidence

- Reviewed migration change: `rpnqouwz/f06c57e2dc85e006b7677191a500542cf5a63c0f`.
- Lead integrated that change unchanged and activated the whole native store plus its root gate without overwriting conflicting data.
- Fresh independent Luna/xhigh review `95bed353-fcc7-4711-a427-51f11c742bcf`: raw PASS for the frozen pre-activation candidate. The reviewer inspected the fixed helper in full and ran it once in memory. It checked nine file hashes, reran 18 read-only Beads commands per store and compared 54 complete recorded captures per store.
- Fresh focused Luna/xhigh review `97d3b090-c0d2-4690-bedf-b458f2b7cf55`: raw PASS for the later documentation/YAML delta only. Its continuation `461b5f3c-b68a-4639-afaf-c44409afb3d2` passed the repository-only ignore compatibility fix and prior focused consistency. Neither was a new full source/native audit.
- The reviewed `.beads/.gitignore` was aligned byte-for-byte with the existing stage-generated file. Root ignore rules exclude native data and the root gate while retaining the two setup files. No native companion was skipped to bypass a copy conflict.
- All children reached observed process-terminal state. Raw reviews and failed receipts are retained.

## Native recovery and canonical check

The original stage backup was restored into a new, separately initialized private store whose count was verified as zero before restore. The original full database comparison matched 54 complete outputs per store, including all 32 tables/views, full fields and metadata, graph, unlimited issue histories/events, journal, provenance and the full recorded Dolt log.

After YAML-only corrections, replay captures used seven explicit known-key getters instead of the full configuration listing: 60 captures per store. Exports and all unlimited histories/events were unchanged. No database reinitialization, reimport or recovery rerun was used for those YAML-only changes.

Lead then created a NEW canonical native backup and a NEW separately initialized, verified-empty restore. The canonical comparison passed **59 complete outputs per store**: the 60-capture recipe minus the explicitly excluded operational `dolt-status` output. Complete payload/history/table/log checks were retained. Lead refreshed the operational backup afterward.

A direct, bounded independent Conductor check passed canonical `where`, exact export, all seven known settings, all nine reviewed file hashes, Lead's proof and owned modes. This was not another child audit or full suite rerun.

Protected evidence:

- Runtime and source snapshots: `/home/hsa/.local/share/beads-migration-runtimes/invest_calculator`.
- Frozen packet: `handoff/activation-packet.json`, SHA-256 `56a32973a291ffbf526fabe4cda21ea1de45432bb05633385b3ea8806a09444d` under that runtime.
- Direct check: `handoff/direct-canonical-check.json`, SHA-256 `086644e54c745cd07b77a7fff8efeaf8518f379c379589dd49b40e274a3c5a4c` under that runtime.
- Lead proof: `/home/hsa/.local/share/beads-backups/invest_calculator/lead-activation-20261106/verification.json`.
- NEW canonical backup: `/home/hsa/.local/share/beads-backups/invest_calculator/canonical-native-20261106`.
- NEW Lead restore: `/home/hsa/.local/share/beads-migration-runtimes/invest_calculator/lead-new-restore-20261106`.
- Operational backup: `/home/hsa/.local/share/beads-backups/invest_calculator/native`.

These artifacts remain outside the removable execution workspace. Native data is ignored; cloning or pushing code does not restore it. JSONL is not a recovery backup.

## Preserved limitations

The first initialization used THREE incorrect keys: `local-only`, `export.auto-stage` and `sync.auto-push`. Do not claim the intended guards were all effective from first initialization. Exact before/after receipts are retained. Owned stage, restore and reviewed setup YAML were corrected to the seven actual keys: `dolt.local-only: true`, `dolt.auto-push: false`, `backup.enabled: false`, `backup.git-push: false`, `export.auto: false`, `export.git-add: false`, and `metrics.disabled: true`. Read-only known-key getters verified the current values. The corrections were local YAML only, not database replay or global repair.

Effective metrics are OFF on this machine with global configuration provenance. A local YAML literal is not portable privacy assurance. No metrics global setter was used. Recorded remotes were empty. No network or unexpected global write was observed; those observations do not prove absolute absence of outside actions.

Recovery evidence is same-machine only. The journal is empty and disabled; empty journal/provenance data is not independent mutation evidence. Embedded `bd sql` and a standalone `bd journal` command were unavailable; failed receipts were retained. Authorized writer-only read queries and full Dolt log captures supplied the native table evidence. Reviewers did not run standalone Dolt.

No product tests, UI/browser checks, financial/tax review, release approval or queued human-review work was performed. No installs, services, publication, deployment, bookmark changes or pushes were authorized by this migration.

Lead retains workspace/tab cleanup ownership. Central coordination closure remains subject to Lead inspection and an explicit serialized write turn; it is not asserted by this report.
