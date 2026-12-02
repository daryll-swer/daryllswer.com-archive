# Active Archive Plan

## Current Objective

Skip confirmed superseded Pages runs without weakening the exact-revision
deployment guard. Baseline: `7a677db`.

## Work and Completion Gates

1. Complete: classify confirmed fast-forwards as skips before checkout, before artefact
   upload and immediately before deployment; fail closed on other mismatches.
2. Complete: verify skip paths, real failures, no-op and retry behaviour,
   and unchanged private-backup evidence requirements with fixtures.
3. Complete: published as `4bade13`; exact-revision
   [CI](https://github.com/daryll-swer/daryllswer.com-archive/actions/runs/46967734352)
   and [Pages](https://github.com/daryll-swer/daryllswer.com-archive/actions/runs/46967734406)
   passed. Pages deployment `8237992161` served the committed homepage.
   No live stale run or manual backup was triggered.

## Owner Follow-ups

- Google Search Console: verify homepage indexing and sitemap Success. Earlier
  fetch tests passed; account-level acceptance remains unverified.
- Bing Webmaster Tools: optional registration/import decision.
- No open public dependency PRs as checked on 3 December 2026.
  Dependabot opens PRs and CI tests them; manual approval remains required.
- VoiceOver is cancelled. Backup setup and same-URL media detection are
  complete. GitHub-only continuity is an accepted limit.

## Constraints

Preserve rights, article/media bytes, source-first SEO, atomic reconciliation,
source-freeze safeguards, schedules and permissions. No payment method, paid
capacity, history rewrite or accelerated backup retries. The private backup
repository, tooling pin and schedule are out of scope. Historical approvals
are evidence, not permission for a new consequential action.

## Next Pickup

Read [AGENTS.md](AGENTS.md), then this plan and
[the current ledger](IMPLEMENTATION_STATUS.md). Inspect current Git and remote
state before continuing. For the efficiency comparison, use the next normal
scheduled canonical run on `c418c81` or a descendant and compare media checks
and reconciliation timings using the ledger baseline. At the next scheduled
backup, verify the snapshot against the public revision it selected before
claiming the dependency merges are backed up. Do not dispatch extra runs or
rely on a prior chat, worker or local temp path.

## References

- [Architecture](ARCHITECTURE.md), [decisions](docs/DECISIONS.md),
  [escalation rules](ESCALATION.md)
- [Maintenance](docs/MIRRORING.md), [preservation](docs/PRESERVATION.md),
  [source recovery](docs/SEO_RECOVERY.md)
- [Historical plan](docs/history/PLANS-through-2026-11-16.md) and
  [historical ledger](docs/history/IMPLEMENTATION_STATUS-through-2026-11-16.md)
  are superseded checkpoints, not current instructions.
