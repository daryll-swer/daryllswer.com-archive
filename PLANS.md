# Active Archive Plan

## Current Objective

Allow canonical article edits to remove optional embeds without blocking
publication. Then verify the next normal canonical and private backup runs.
Dependabot setup, the backup-template alignment and the superseded Pages fix
are complete.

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
4. Complete: enabled and verified repository-level Dependabot alerts and
   security-update PRs in both repositories. Public routine updates are
   unchanged; private monthly Actions-only configuration is published.
   Keep all merges manual.
5. Complete: verified both rewritten main histories and the private snapshot
   bound to public `3ed9643`. Older GitHub-managed refs were left unchanged.
6. Pending: verify the validator fix through CI and Pages on its exact release
   revision. At the next normal canonical run, confirm the source edit reaches
   the published IPv6 guide. Verify the next normal backup separately and
   continue collecting canonical timings. Do not dispatch either workflow.

## Owner Follow-ups

- Google Search Console: verify homepage indexing and sitemap Success. Earlier
  fetch tests passed; account-level acceptance remains unverified.
- Bing Webmaster Tools: optional registration/import decision.
- Review dependency PRs when opened. Public CI tests them; manual approval
  remains required in both repositories.
- VoiceOver is cancelled. Backup setup and same-URL media detection are
  complete. GitHub-only continuity is an accepted limit.

## Constraints

Preserve rights, article/media bytes, source-first SEO, atomic reconciliation,
source-freeze safeguards, schedules and permissions. No payment method, paid
capacity, history rewrite or accelerated backup retries. Private changes are
limited to Dependabot settings, its configuration and operating guidance.
Keep the backup workflow, tooling pin, guard and schedule unchanged.
Historical approvals are evidence, not permission for a new consequential action.

## Next Pickup

Read [AGENTS.md](AGENTS.md), then this plan and
[the current ledger](IMPLEMENTATION_STATUS.md). Inspect current Git and remote
state before continuing. The 8 December backup did not start on a runner;
the cause is not confirmed. At the next normal scheduled backup, verify the
package against its selected, successfully deployed public revision. Compare
that revision to current public `main` and verify the reviewed `lxml` and
`nh3` locks. Compare differently numbered historical revisions by content,
not by ancestry to superseded commit IDs.
If the runner remains blocked and included allowance is available, prepare
a GitHub Support report for owner review. Do not dispatch extra runs.
Compare the next three normal canonical runs before proposing more audit
optimisation; use the 30 November and 7 December timings in the ledger.

## References

- [Architecture](ARCHITECTURE.md), [decisions](docs/DECISIONS.md),
  [escalation rules](ESCALATION.md)
- [Maintenance](docs/MIRRORING.md), [preservation](docs/PRESERVATION.md),
  [source recovery](docs/SEO_RECOVERY.md)
- [Historical plan](docs/history/PLANS-through-2026-11-16.md) and
  [historical ledger](docs/history/IMPLEMENTATION_STATUS-through-2026-11-16.md)
  are superseded checkpoints, not current instructions.
