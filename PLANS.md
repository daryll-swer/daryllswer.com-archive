# Active Archive Plan

## Current Objective

Public mirror efficiency and maintainability. Baseline: `379a384`.
The human-first README and chat-independent handoff are already published;
see the implementation ledger for their evidence.

## Work and Completion Gates

1. Complete locally: digest-only media audit results and benchmark, preserving full
   downloads, image validation, safety limits and independent staging checks.
2. Complete locally: shared CI/Pages verification and replacement of the deploy-only checkout
   with a fail-closed current-main API check.
3. Release: verify exact-revision CI/Pages and compare the next normal scheduled
   reconciliation without an extra dispatch. See the ledger for the local
   checks and the baseline run to compare against.

## Owner Follow-ups

- Google Search Console: verify homepage indexing and sitemap Success. Earlier
  fetch tests passed; account-level acceptance remains unverified.
- Bing Webmaster Tools: optional registration/import decision.
- VoiceOver is cancelled. Backup setup, dependency approvals and same-URL
  media detection are complete. GitHub-only continuity is an accepted limit.
  None of these is a new owner decision.

## Constraints

Preserve rights, article/media bytes, source-first SEO, atomic reconciliation,
source-freeze safeguards, schedules and permissions. No payment method, paid
capacity, history rewrite or accelerated backup retries. The private backup
repository, tooling pin and schedule are out of scope. Historical approvals
are evidence, not permission for a new consequential action.

## Next Pickup

Read [AGENTS.md](AGENTS.md), then this plan and
[the current ledger](IMPLEMENTATION_STATUS.md). Inspect current Git and remote
state before continuing. Check release evidence against the published SHA.
If CI and Pages passed, use the next normal scheduled canonical run on that
revision or a descendant to compare media checks and reconciliation timings.
Do not depend on a prior chat, worker session or local temp path. The account
follow-ups above are separate.

## References

- [Architecture](ARCHITECTURE.md), [decisions](docs/DECISIONS.md),
  [escalation rules](ESCALATION.md)
- [Maintenance](docs/MIRRORING.md), [preservation](docs/PRESERVATION.md),
  [source recovery](docs/SEO_RECOVERY.md)
- [Historical plan](docs/history/PLANS-through-2026-11-16.md) and
  [historical ledger](docs/history/IMPLEMENTATION_STATUS-through-2026-11-16.md)
  are superseded checkpoints, not current instructions.
