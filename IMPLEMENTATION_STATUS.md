# Current Implementation Status

## Security Update Trial, 29 December 2026

- [Report-only evaluator](docs/MIRRORING.md#security-update-dry-run) and
  security-only groups added. No merge permission or stored credential.
  PR CI identifies the checked-out merge separately from the PR head.
- All 13 targeted tests passed, including service errors, stale evidence,
  forged identities, a routine bump fixing an advisory and refusal of
  unrelated changes. The four installed pins matched all 301 PyPI file
  hashes at inspection. The Pillow advisory still listed no first fix.
- Review identified two cases for refusal: a first fix from a different
  affected range and a target flagged outside reviewed advisories. Coverage
  now includes ambiguous ranges, unreviewed advisories and malware reports.
- Check the [release PR](https://github.com/daryll-swer/daryllswer.com-archive/pulls?q=is%3Apr+head%3Acodex%2Fsecurity-pr-dry-run+base%3Amain)
  for review and exact-revision CI/Pages evidence. The first eligible
  [live report](https://github.com/daryll-swer/daryllswer.com-archive/actions/workflows/security-update-dry-run.yml)
  and its independent verification are pending. All merges remain manual.

## Pillow Advisory, 29 December 2026

- [GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
  affects ImageMath integer arithmetic. The archive pins Pillow 13.0.0.
  [Upstream merged the fix](https://github.com/python-pillow/Pillow/pull/10641)
  but the advisory and PyPI did not list a patched release at review time.
  The public entry point and lock account for two reports. Their snapshot
  copies are recovery data; the backup workflow does not install them.
- No ImageMath use found in the archive scripts. On `5ec910d`, benign TIFF
  bytes named as PNG reached both the optional dimension probe and the
  favicon decoder. The weekly audit already rejected them. Decoder limits
  and a regression against direct ImageMath imports are defence in depth,
  not a patch to Pillow. The version update remains pending in [PLANS.md](PLANS.md).
- Local checks on CPython 3.12 with the hash lock: 211 tests passed,
  including offline restore, both TIFF regressions and optional dimension
  failure under strict warnings. All 71 stored image records matched their
  dimensions and SHA-256; two existing large-image warnings remained. The
  dimension pass did not load ImageMath. Compilation, offline validation
  (zero errors and warnings), public-safety scanning and whitespace checks
  passed. Rendering all 19 articles left generated files unchanged.

## Source-Driven Validation Audit

- The [21 December sync](https://github.com/daryll-swer/daryllswer.com-archive/actions/runs/50780068121)
  committed `ce1ca04`. The [Pages build](https://github.com/daryll-swer/daryllswer.com-archive/actions/runs/50780286332)
  failed before deployment. Reproduced the test expecting a former episode
  URL in the changed guide. Controlled examples now cover changed, repeated
  and absent links, removed players and safe fallbacks. The current archive
  is rendered and validated separately.
- Reviewed WordPress ingestion, drift, atomic sync, media, rights, Markdown,
  sanitisation, navigation, workbook generation, SEO, RSS, sitemaps, schemas,
  browser and regression tests, Make targets, Actions and preservation tools.
  Sheet conversions now follow eligible references per article, not a slug.
  A truncated capture previously passed offline checks. Stored-file checksums
  now bind source and Markdown. Check article identity and agreement between
  REST and public HTML (including images) before replacement, then check external links and
  embed fallbacks against the capture. Blank or inconsistent bodies block
  updates. A theme change may require reviewing the body boundary.
- Reproduced a truncated Markdown destination containing an unmatched
  closing parenthesis in the Edge Router guide. Re-conversion from the
  saved fragment added only the two URL delimiters and updated the Markdown
  checksum. Repeat conversion was identical. No source, asset or Pages
  reader bytes changed.
- Removed inventory assumptions from browser samples, reservation groups,
  monitoring, restore diagnostics and SEO tests. Compare hierarchy parents
  and exact range membership. RSS uses recorded bylines and verifies ordered
  items. Quoted upload URLs and ordinary prose are not network references
  or WordPress footers.
- Retained the registered sheet mapping, ownership gate for archived ID
  `5324`, documented source-sitemap exception, ten-item RSS limit, safety
  filters, byte preservation, freeze, retirement and deployment safeguards.
  Fixed example IDs and URLs in isolated fixtures are not live requirements.
- Local rehearsal: five routes at eight widths in headless Chrome, including
  keyboard, print, enlarged text and no-script checks. A disposable frozen
  archive with the repost retired rendered 18 readers and passed offline
  validation. No live freeze, retirement or manual backup. Public release
  evidence belongs on the release PR. Private runner availability remains
  separate and unverified by this audit.

## Source Embed Removal

- The [14 December scheduled canonical run](https://github.com/daryll-swer/daryllswer.com-archive/actions/runs/49367111920)
  reconciled one changed post on the runner, then validation rejected the IPv6
  guide for missing its optional podcast wrapper. No update was pushed.
- The canonical guide now has plain podcast links without a player. The fix
  removes the obsolete layout requirement, not the workbook, visual or
  sanitisation safeguards. Verify publication and the next normal refresh
  separately; do not dispatch either scheduled workflow.
- A targeted live capture in a disposable checkout reproduced the sole
  validation error before the fix and passed after it, retaining three
  Packet Pushers links with no iframe or wrapper. All 197 tests, offline
  checks and deterministic rendering passed. A separate local media audit
  was incomplete after two fetch timeouts (67 of 69 checked); automated
  reconciliation correctly took no action. No workflow guard was changed.

## Backup Recovery and Dependency Monitoring

- The 8 December scheduled backup was blocked before preparation started;
  publication was skipped. The error did not identify a workflow step or
  establish allowance exhaustion. Account usage was not verified. No billing
  changes or manual backup were made.
- Reverified all 507 files of the retained package against its recorded
  public source `7b9dbb8`, including provenance and checksums. On 9 December,
  it was eight commits behind public `main` at `b66482d` and did not contain
  `c8d87d6`. Recovery remains pending a successful normal scheduled refresh.
- Repository-level Dependabot alerts and security-update PRs were enabled
  and read back on both repositories on 9 December. The initial alert queries
  returned zero open alerts, not proof of a completed scan. Keep the public
  monthly Python and Actions checks. The published private configuration
  requests monthly Actions-only version checks with at most two open routine
  update PRs; the backup workflow blob and snapshot tree are unchanged.
  Updates remain manual-review only. The trusted-tooling pin is separate.
- The public backup template now matches the private workflow's reviewed
  `actions/upload-artifact` v7.0.2 pin. No private workflow, permission,
  schedule, tooling pin or snapshot change is part of this alignment.
  Verify the next normal scheduled refresh before claiming it includes
  `c8d87d6` or the updated `lxml` and `nh3` locks.
- The 9 December template release passed exact-revision
  [CI](https://github.com/daryll-swer/daryllswer.com-archive/actions/runs/48241661342)
  and [Pages](https://github.com/daryll-swer/daryllswer.com-archive/actions/runs/48241661408);
  deployment `8401355665` served the expected homepage bytes. Treat these as
  historical release results, not evidence for a later commit.

## Superseded Pages Runs

- The [delayed run for `6427709`](https://github.com/daryll-swer/daryllswer.com-archive/actions/runs/46948472598)
  stopped before deployment after main advanced. The public workflow now
  reports a confirmed fast-forward as a skip and explicitly says the old
  revision was not deployed. Unexpected history and ref/API errors still fail.
- The shared revision check runs before checkout, before artefact upload
  and immediately before deployment. Triggers, action pins, permissions,
  serialisation and exact-current-revision backup evidence checks are unchanged.
- All 192 regression tests, lock/compilation checks, offline validation,
  public-safety scanning and whitespace checks passed. Stale timing and
  failure paths were tested with fixtures; the render was byte-identical.
  Verify public CI and the actual Pages deployment against the release SHA
  using the [handoff guide](docs/HANDOFF.md#publication-evidence). Do not
  manufacture a live stale run or dispatch a backup.

## Archive SEO Fallback Preview

- Approved at baseline `c418c81` and implemented as documentation and
  a regression test. The per-route preview is in
  [SEO recovery](docs/SEO_RECOVERY.md#approved-fallback-preview).
- The test renders all three fixture states offline, checking stable HTML
  metadata, route-specific robots directives, exact sitemap membership,
  RSS item order and archive URLs, and external-original rights provenance.
- All 188 regressions passed, plus lock verification, compilation, offline
  validation (zero errors/warnings), public-safety and whitespace checks.
  A normal-state render produced byte-identical generated output. No renderer,
  workflow, source status or deployed SEO settings changed. Verify publication
  against the exact release commit using [the handoff guide](docs/HANDOFF.md).

## Verified Dependency Merges

- [PR #6](https://github.com/daryll-swer/daryllswer.com-archive/pull/6)
  updated `nh3` to 0.3.8 and merged as `0aeae52`. All 188 tests passed on
  the proposed merge; all 52 locked release hashes matched PyPI, and the
  generated output was unchanged. Exact-revision
  [CI](https://github.com/daryll-swer/daryllswer.com-archive/actions/runs/46948154069)
  and [Pages](https://github.com/daryll-swer/daryllswer.com-archive/actions/runs/46948164749)
  passed. Pages deployment: `8235494968`.
- [PR #5](https://github.com/daryll-swer/daryllswer.com-archive/pull/5)
  was refreshed to [`lxml` 6.2.1](https://github.com/lxml/lxml/releases/tag/lxml-6.2.1)
  against `0aeae52`, retaining `nh3` 0.3.8. All 164 release hashes matched PyPI,
  all 188 local tests and [PR CI](https://github.com/daryll-swer/daryllswer.com-archive/actions/runs/46949255269)
  passed, and generated output was unchanged. The squash merge `c681b89`
  matched the tested tree. Exact-revision
  [CI](https://github.com/daryll-swer/daryllswer.com-archive/actions/runs/46949555396)
  and [Pages](https://github.com/daryll-swer/daryllswer.com-archive/actions/runs/46949567155)
  passed. Pages deployment `8235644577` served the expected homepage and sitemap bytes.
- Both updates were reviewed and merged manually. The public PR queue was
  empty on 3 December 2026. No manual backup was triggered; these merges
  do not establish that a later scheduled snapshot has captured them.

## Verified Scheduled Backup

- The [1 December scheduled run](https://github.com/daryll-swer/daryllswer.com-archive-backup/actions/runs/46762076826)
  passed both preparation and publication. On 3 December 2026, the
  snapshot's recorded source commit
  `7b9dbb85a1605f3dbf0cc93c8c6e2ee20558fd14` matched public `main` exactly.
- The stored manifest's SHA-256 matched the backup record. The copies of
  `docs/SEO_RECOVERY.md` and `tests/test_archive_seo.py` matched their public
  Git blobs byte-for-byte. This is a point-in-time receipt, not a claim that
  later public commits are already backed up. No manual run was triggered.
- As checked on 3 December, the private repo had no open PRs and no active
  Dependabot configuration. Snapshot refreshes copy public releases as data;
  the private workflow's own action pins and trusted tooling pin require
  separate review. Auto-merge remains off in both repositories.

## Main Archive Efficiency and Maintainability

- Baseline: public `main` at `379a384`. The public workflow has a standard
  hosted runner; this work does not change private backup allowance or policy.
- A local PNG benchmark ran the same seven iterations per revision with locked
  CPython 3.12 dependencies, real image decoding and bounded subprocesses.
  Both versions fetched two fixture responses totalling 6,302,343 bytes and
  reported identical update records. Worker result serialisation dropped
  from 6,302,409 to 174 bytes; local asset hash opens dropped from six to three.
  Median wall time was 70 ms before and 64 ms after on this fixture; neither
  production time nor peak process-tree memory was measured.
- Reproduce with `python tests/benchmark_media_audit.py <checkout>` for each
  revision after installing the locked dependencies. The fixture has no
  upstream network dependency.
- All 187 regressions passed, including unchanged/shared URLs, incomplete
  responses, timeouts, stale staged bytes, and wrong, malformed or unavailable
  GitHub ref data. Hash-lock consistency, compilation, offline validation
  (zero errors/warnings), public-safety and whitespace checks passed.
- Production comparison: the [30 November baseline](https://github.com/daryll-swer/daryllswer.com-archive/actions/runs/46432381821)
  took 60 seconds total, 27 for drift/media audit and 14 for reconciliation.
  The [7 December run](https://github.com/daryll-swer/daryllswer.com-archive/actions/runs/47832489270)
  took 76, 64 and 1 seconds respectively. It checked all 69 media URLs
  (59,449,688 bytes) and made no content changes; the baseline updated
  seven posts. These are not like-for-like comparisons. Compare the next
  three scheduled runs; do not dispatch additional runs or weaken media checks.

## Human-First README and Chat-Independent Handoff

- Published 2026-11-20. The handoff changes and snapshot format migration
  are complete.
- Baseline: clean `main`, matching remote
  `9d201c713dabed3f94a3deca8c74f1d34019707d`.
- Implementation and review are complete. No previous agent session is
  required to resume.
- Documentation is implemented locally. Read-only offline validation reports
  zero errors/warnings; safety and whitespace checks pass. Two renders leave
  reader pages, source/media, workbook output and favicon bytes unchanged.
- All 176 regressions pass, including 32 preservation/backup tests and five
  handoff checks. The repository-only recovery review identified the current
  task, owner actions and operating procedures without chat context. Follow-up
  fixes clarify trusted verification tooling, current deployment evidence,
  future pin transitions and the external Python environment.
- Legacy/current transition tests pass, including same-source migration,
  no-op repeats, exact file/byte binding, provenance rejection and rollback.
  A package of the clean implementation commit contains 506 payload files;
  extraction/checksum verification passes. Offline browser checks pass for the
  homepage, DS/Swer articles, workbook and visual, with all images/fonts loaded,
  63 disclosures expanded, zero external requests and zero page errors. The
  existing private snapshot also passes offline verification.

## Delivery Evidence

- Documentation commit: `94dcbfc`.
- Implementation and adopted tooling:
  `2015bc23d68cb3a641e81e135185e81d6167ebb9`.
- Exact-revision [CI](https://github.com/daryll-swer/daryllswer.com-archive/actions/runs/44637854576)
  and [Pages](https://github.com/daryll-swer/daryllswer.com-archive/actions/runs/44637854587)
  passed. Deployment `7928691084` records that SHA and successful status at
  `https://daryll-swer.github.io/daryllswer.com-archive/`.
- The public GitHub README was inspected in headless Chrome: labelled archive
  link before the logo, semantic asset links and exact short agent footer;
  no overflow at 390/1280 px, plus desktop screenshot inspection at 1440 px.
- Live homepage, DS/Swer article routes, workbook, IPv6 visual and favicon
  returned HTTP 200 with bytes identical to the reviewed generated files.
- Private backup tooling variable was read back as the full implementation SHA;
  `BACKUP_ZERO_PAID_OVERAGE_VERIFIED=true`, workflow, schedule and permissions
  are unchanged. Private README receipt: `700187c`. No extra backup dispatch
  or historical payload edit occurred.
- The 24 November scheduled backup run `45419053895` completed preparation
  and publication for source `b16365d`. The published snapshot's manifest
  digest matched the backup record; its `snapshot/data/PLANS.md` matched
  the source Git blob. This proves migration, not current backup freshness.
- This documentation receipt is a successor to the tested implementation.
  Verify the currently deployed SHA afresh using [HANDOFF.md](docs/HANDOFF.md),
  rather than treating the historical run IDs above as current-state proof.

## Previous Verified Delivery

The canonical URL fix `ccd62b7` and post-2931 refresh `fa574f4` were recorded in
`9d201c7`. Fix CI `43861405062`, fresh reconciliation `43861579956` and successor
Pages `43861732119` passed. These are historical observations, not current
service-health claims. Full evidence is in the
[historical ledger](docs/history/IMPLEMENTATION_STATUS-through-2026-11-16.md).

## Pending Actions and Authority

Known engineering limitation outside this change: the canonical checker's
`--dry-run` can backfill missing raw-content fingerprints before its dry-run
exit. The handoff guide requires a disposable checkout for that diagnostic;
reconciliation behaviour was not changed. This is not a new owner decision.

[PLANS.md](PLANS.md#owner-follow-ups) is the single current owner-action list.
No billing, VoiceOver, backup-setup or continuity decision is outstanding.
For current operation use [maintenance](docs/MIRRORING.md) and
[preservation](docs/PRESERVATION.md), not historical task instructions.
