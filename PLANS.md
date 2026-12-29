# Active Archive Plan

## Current Objective

Publish a read-only trial of security-only dependency decisions in the public
archive. Keep merges manual until regression tests and one genuine eligible
live trial have been independently verified. No stored credentials, simulated
production vulnerability, private changes or manual backup.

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
6. The canonical update reached `ce1ca04`. Its Pages build failed on a test
   tied to an obsolete link. Reproduced on the same revision.
7. Complete locally: audit capture, conversion, rendering, validation,
   tests, workflows and preservation. Check variable content against each
   capture, keep policy fixed and test broken conversions separately.
8. Complete: [source audit release](https://github.com/daryll-swer/daryllswer.com-archive/pull/7)
   reached `92a1de8`; the next scheduled reconciliation and Pages succeeded.
9. Complete: [decoder boundaries and release evidence](https://github.com/daryll-swer/daryllswer.com-archive/pull/8#issuecomment-8179398111)
   reached `f1c3aa0`. This is not a Pillow version upgrade.
10. Pending upstream: verify the patched stable distribution, update the
    direct requirement and hash lock together and check both Dependabot
    manifests. Verify the normal scheduled snapshot after deployment.
11. Implemented: [security trial](docs/MIRRORING.md#security-update-dry-run)
    and refusal tests. Verify independent review, PR checks, CI and Pages
    for the release via the ledger's evidence links.
12. Pending: verify a real eligible Dependabot security PR in report-only
    mode. Ordinary updates and synthetic tests cannot satisfy this gate.
    A later reviewed change is required to enable any automated writes.

## Owner Follow-ups

- Google Search Console: verify homepage indexing and sitemap Success. Earlier
  fetch tests passed; account-level acceptance remains unverified.
- Bing Webmaster Tools: optional registration/import decision.
- Review dependency PRs when opened. Public CI tests them; manual approval
  remains required in both repositories.
- VoiceOver is cancelled. Backup setup and same-URL media detection are
  complete. GitHub-only continuity is an accepted limit.

## Constraints

Preserve rights, source and media bytes, source-first SEO, atomic reconciliation,
source-freeze safeguards, schedules and permissions. No payment method, paid
capacity, history rewrite or accelerated backup retries. No private changes.
Keep the backup workflow, tooling pin, guard and schedule unchanged.
Historical approvals are evidence, not permission for a new consequential action.

## Next Pickup

Check the public trial release and [live evidence requirements](docs/MIRRORING.md#security-update-dry-run)
before considering activation. Do not treat a green report as approval.
Read [AGENTS.md](AGENTS.md), then this plan and
[the current ledger](IMPLEMENTATION_STATUS.md). Inspect current Git and remote
state before continuing. Check the [Pillow advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
and [release history](https://pypi.org/project/pillow/#history) before
updating the [locked dependencies](docs/MIRRORING.md#maintainer-workflow).
Keep the alerts open until the affected versions are replaced. Verify the
next normal backup against its recorded deployed revision, compare to public
`main` and check the reviewed locks. A blocked run leaves the previous
snapshot intact. If a runner is still blocked with included usage available,
prepare a GitHub Support report for owner review. Do not dispatch extra runs.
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
