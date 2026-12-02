# Active Archive Plan

## Current Objective

Document the approved three-state SEO fallback and verify the rendered
metadata, sitemap and RSS in an isolated regression test. Baseline: `c418c81`.

## Work and Completion Gates

1. Complete: record what changes for each reader route in the recovery guide.
2. Complete: verify all three fixture states offline and compare normal-state
   output byte-for-byte against the baseline.
3. Complete: documentation and regression test published at `7b9dbb8`;
   exact-revision [CI](https://github.com/daryll-swer/daryllswer.com-archive/actions/runs/46509341744)
   and [Pages](https://github.com/daryll-swer/daryllswer.com-archive/actions/runs/46509341634)
   passed. No production SEO changes or forced fallback.
4. Complete: the 1 December scheduled backup captured that same commit;
   see the [backup receipt](IMPLEMENTATION_STATUS.md#verified-scheduled-backup).

## Owner Follow-ups

- Google Search Console: verify homepage indexing and sitemap Success. Earlier
  fetch tests passed; account-level acceptance remains unverified.
- Bing Webmaster Tools: optional registration/import decision.
- Public dependency review: [PR #5 (lxml)](https://github.com/daryll-swer/daryllswer.com-archive/pull/5)
  and [PR #6 (nh3)](https://github.com/daryll-swer/daryllswer.com-archive/pull/6)
  passed CI separately and share dependency files. Review and merge one at
  a time; recheck the second against the updated `main`. Dependabot opens
  PRs and CI tests them; passing CI does not replace manual approval.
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
state before continuing. Verify release evidence against the exact commit;
there is no live fallback to trigger. For the separate efficiency comparison,
use the next normal scheduled canonical run on `c418c81` or a descendant and
compare media checks and reconciliation timings using the ledger baseline.
Do not dispatch an extra run or rely on a prior chat, worker or local temp path.

## References

- [Architecture](ARCHITECTURE.md), [decisions](docs/DECISIONS.md),
  [escalation rules](ESCALATION.md)
- [Maintenance](docs/MIRRORING.md), [preservation](docs/PRESERVATION.md),
  [source recovery](docs/SEO_RECOVERY.md)
- [Historical plan](docs/history/PLANS-through-2026-11-16.md) and
  [historical ledger](docs/history/IMPLEMENTATION_STATUS-through-2026-11-16.md)
  are superseded checkpoints, not current instructions.
