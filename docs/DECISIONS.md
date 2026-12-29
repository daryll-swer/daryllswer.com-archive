# Decisions

## 2026-12-29: Security Updates Start With a Read-Only Trial

- Limit the prospective exception to manual merging to eligible public
  Python security fixes. Routine upgrades, major versions, workflow actions
  and private tooling stay manual. Until activation **all** merges stay manual.
- Use GitHub's [security-only groups](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference#groups)
  and [public advisories](https://docs.github.com/en/rest/security-advisories/global-advisories)
  without a stored token or a new service. A routine bump can incidentally fix
  an advisory; neither version comparison nor a PR label proves provenance.
- Require passing regression tests and [one independently verified live
  trial](MIRRORING.md#security-update-dry-run) before reviewing activation.
  Prefer manual review to guessing when upstream metadata or APIs change.
  No automatic transition or change to branch policy in this phase.

## 2026-11-20: Human-First Entry Point and Durable Handoff

- Keep the README concise for human visitors: title and labelled archive link
  before the logo, compact guides/rights information and a short AI footer.
- Direct fresh agents through repository instructions, current plan/ledger and
  relevant architecture/runbooks. Historical checkpoints move to `docs/history/`
  with explicit supersession labels. Past approvals and worker sessions are
  not present authority or dependencies.
- Preserve `PLANS.md` in exports alongside the existing ledger. A narrowly
  recognised legacy tooling policy may verify older snapshots without that
  file; new packages must match the current complete file-selection policy.
  Never run old snapshot code to select its policy or relax byte verification.
- Adopt a new separately reviewed tooling pin only after transition tests and
  exact-revision CI/Pages succeed. Leave schedule, guard and permissions
  unchanged; production inclusion awaits the next normal weekly backup.
- No history rewrite, paid operation or guarantee of perpetual service is
  introduced. Account access remains separate from documentary recovery.

## 2026-11-04: Permanent Free-Tier Preservation

- No payment method may be added for this archive or its backup operation.
  Operation must remain within GitHub's free tier. Do not purchase capacity,
  enable paid overage, upgrade to a paid plan, or request payment-method setup
  as a recovery step. This supports unattended preservation after the owner
  is unavailable; it is not a pending billing choice.
- Preserve the last verified snapshot on failure or allowance exhaustion;
  permit the next normal weekly attempt even if multiple weeks remain blocked.
  No accelerated retries, paid fallback or manufactured keepalive commits.
- Retain the existing workflow guard, tooling pin, schedule and permissions.
  The guard records the approved basis, not continuous billing inspection.
- This supersedes earlier conditional budget/payment guidance and associated
  reminders. GitHub-only continuity remains accepted, without a guarantee of
  perpetual availability, free allowances, scheduling or account continuity.
- Documentation changes do not rewrite history or mutate old backup payloads;
  new snapshots carry updated guidance through the normal verified workflow.

## 2026-11-03: Private Snapshots and Bounded Media Audits

The spending-policy wording in this historical decision is superseded by the
permanent free-tier decision above; it is not a new budget-setup instruction.

- Decision: use a separate private repository for verified current-tree BagIt
  snapshots, retaining snapshot history but not copying development history.
  GitHub-only continuity is an accepted limitation, not independent redundancy.
- Schedule: Tuesday 04:17 UTC, conditional on a verified zero-paid-overage
  control for compute and Actions storage. A blocked or failed run preserves
  the last good snapshot; the next weekly event retries. Monthly allowance
  exhaustion may block multiple weeks. No paid upgrade or retry loop is implied.
- Trust boundary: pinned backup tooling reads an explicitly selected public
  checkout only after exact-revision validated deployment evidence. Snapshot
  scripts/workflows are data, never execution authority for the backup job.
- Media policy: full-byte weekly audits of approved, already archived URLs;
  two concurrent downloads, 20-second requests, 32 MiB/file, 256 MiB/audit,
  15-minute deadline. Hash changes join atomic post reconciliation, never
  retirement or source-health failure accounting. Unchanged bytes are a no-op.
- Freshness claims cover bytes actually served by upstream caches, not unseen
  origin state. Separate archive-media timestamps preserve source dates.
- Owner decisions: VoiceOver cancelled; search discovery follow-up remains
  pending. Implementation and deployment evidence belongs in the status ledger.
- Primary references: [GitHub token scope](https://docs.github.com/en/actions/concepts/security/github_token),
  [budget controls](https://docs.github.com/en/billing/how-tos/set-up-budgets),
  [Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions).

## 2026-11-01: Harden Integrity, Publication and Local Preservation

- Decision: Separate offline integrity from live-source comparison. Persist
  legitimate pending retirement evidence without weakening mutation gates.
  Access restrictions, invalid responses, unexpected-host redirects and
  internal defects do not count towards source freeze.
- Decision: Treat source HTML as untrusted. Use a maintained allowlist
  sanitiser for reader/RSS content and separately contain published evidence.
  Preserve technical content, stable anchors, colour markup and exact media.
- Decision: Use read-only push/PR CI and hash-locked dependencies with
  SHA-pinned Actions. Publish validated revisions through an explicit Pages
  artefact workflow shared by maintainer and automated changes. Deployment
  failure is independently retryable; no history rewrite is involved.
- Deployment hand-off: use a fresh, successful-main-only `workflow_run` after
  reconciliation so the event SHA matches the bot's final commit. A reusable
  workflow retains its caller's event SHA even after checkout changes; the
  pinned deploy-pages action records `GITHUB_SHA` as its build version.
- Decision: Keep this one repository and its project URL. Remove the
  ineffective project-subdirectory robots file; retain reader robots
  metadata, absolute sitemap, visible sitemap navigation and direct Search
  Console submission.
- Decision: Add an approved-commit local BagIt-compatible export and restore
  test. Off-site storage, WARC capture and an external scheduler are deferred.
  A local package is not geographically independent preservation.
- Tradeoff: GitHub remains a shared failure domain for automation, hosting
  and discovery promotion. Scheduled jobs may be delayed or disabled by
  inactivity; no independent watchdog or empty keepalive commits are added.
- Evidence:
  [GitHub custom Pages workflows](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages),
  [scheduled workflow limitations](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows),
  [pip hash-checked installs](https://pip.pypa.io/en/stable/topics/secure-installs/),
  [nh3 sanitisation API](https://nh3.readthedocs.io/en/latest/),
  [Google robots location](https://developers.google.com/crawling/docs/robots-txt/create-robots-txt),
  [BagIt v1.0, RFC 8493](https://www.rfc-editor.org/rfc/rfc8493.html).
- Verification and deployment status are recorded in `IMPLEMENTATION_STATUS.md`;
  these decisions do not assert checks that have not yet run.

## 2026-10-22: Enforce Explicit Proprietary Content Rights

- Decision: Daryll Swer-owned mirrored articles, original media and supporting
  content are copyright 2026 Daryll Swer, all rights reserved. Swer Networks
  retains its proprietary repost ownership. MIT applies only to tooling;
  fonts and third-party material retain their applicable terms.
- Rationale: Rights are an explicit owner-selected archive policy rather than
  an inference from source-site chrome. Every post must expose resolved rights
  metadata and one applicable visible notice.
- Impact: Source-rights filtering is applied before public capture storage.
  Generic filter evidence and stored-file hashes remain separate from raw
  canonical fingerprints. Development-history maintenance is owner-approved
  and performed offline with a private rollback bundle; routine reconciliation
  continues to prohibit history rewriting.

## 2026-07-06: Use Static-Site Page Bundles

- Decision: Store posts as `content/posts/YYYY-MM-DD-slug/index.md` bundles.
- Rationale: This sorts lexically, groups assets with their article, and remains
  compatible with common static-site conventions.
- Impact: Scripts generate one directory per post with sidecar source,
  metadata, and asset manifests.

## 2026-07-06: Preserve HTML Snapshots Alongside Markdown

- Decision: Keep `source/rendered-article.html` and `source/canonical-page.html`
  for each post.
- Rationale: Markdown is readable and diffable, but cannot preserve every
  WordPress block, embed, or layout detail.
- Impact: Consumers can inspect Markdown for readability and HTML for fidelity.

## 2026-07-06: License Scripts and Tooling Under MIT

- Decision: License repository scripts and tooling under MIT.
- Rationale: The owner selected MIT for script/tooling code.
- Impact: MIT applies to `scripts/`, `Makefile`, and repository tooling code.
  It does not apply to mirrored article content, mirrored media, spreadsheet
  content, third-party media, or external artefacts.

## 2026-07-06: Exclude Donation and Support CTAs

- Decision: Remove donation/support calls to action and article blocks linking
  to `/donation/` from generated archive article bodies.
- Rationale: These blocks are live-site operational content, not durable blog
  content. They would become stale or broken if daryllswer.com is no longer
  available.
- Impact: `make sync` filters these blocks, and `make validate` checks they do
  not reappear in generated Markdown, rendered article snapshots, or archived
  REST post JSON.

## 2026-07-06: Exclude Operational Sponsor Lead CTAs

- Decision: Remove sponsor/trial lead CTAs from generated archive article
  bodies when they are operational promotion rather than durable article
  substance.
- Rationale: Trial links and sponsor CTAs can become stale and are not part of
  the long-lived technical article archive.
- Impact: `make sync` filters these blocks, and `make validate` checks they do
  not reappear in generated article files.

## 2026-07-06: Rewrite Numbered Reference Links

- Decision: Rewrite same-article numbered reference links from WordPress
  `#h-references` anchors to the matching source URL in the article's
  References list.
- Rationale: GitHub readers should not be sent back to daryllswer.com just to
  resolve a local reference marker.
- Impact: `make sync` maps reference marker `1`, `2`, etc. to the corresponding
  numbered reference URL, and validation fails if WordPress `#h-references`
  links remain in generated Markdown.

## 2026-07-06: Generate GitHub Pages Site Under docs/

- Decision: Generate the human-readable HTML archive into `docs/` for GitHub
  Pages. The original branch-folder publication mechanism is superseded by
  the explicit validated artefact workflow selected on 2026-11-01.
- Rationale: GitHub repository Markdown remains useful for source inspection,
  but a static HTML site gives readers a proper article index, theme, article
  pages, responsive figures, and spreadsheet landing pages.
- Impact: `make render-site` writes `docs/index.html`, `docs/posts/`,
  `docs/assets/theme.css`, `docs/sheets/`, and `docs/.nojekyll`. These outputs
  are generated artefacts and should be changed via `scripts/render-site.py`.

## 2026-07-06: Keep Archive Links Local Where Possible

- Decision: Rewrite mirrored article links that target archived WordPress media
  or the AS141253 Google Sheet to repository-hosted artefacts.
- Rationale: The archive should remain useful if daryllswer.com or the original
  Google Sheet disappears.
- Impact: `make sync` downloads direct WordPress-uploaded media links and
  rewrites Markdown to local asset/sheet paths. `make render-site` rewrites the
  same links to local Pages assets or sheet pages.

## 2026-07-06: Treat Runtime Embeds as Optional Presentation

- Decision: Convert unsupported embeds to durable Markdown links, while the
  generated Pages site may render iframe wrappers with fallback links.
- Rationale: GitHub repository Markdown does not provide a reliable rich embed
  surface, but Pages can render HTML while still preserving a fallback.
- Impact: Markdown no longer contains raw podcast iframes. Pages article output
  uses `.media-embed` wrappers and `make validate` checks the IPv6 article has
  the expected embed treatment.

## 2026-07-06: Normalise Generated Text Artefacts

- Decision: Normalise generated text artefacts before writing them into the
  repository.
- Rationale: The repository declares `*.csv text eol=lf`; preserving source
  CRLF from Google and trailing whitespace from generated HTML creates avoidable
  Git churn.
- Impact: `scripts/export-google-sheet.py` writes LF-normalised CSV files and
  whitespace-normalised Google Sheet HTML snapshots. `scripts/render-site.py`
  strips trailing line whitespace from generated Pages text output.

## 2026-07-06: Keep README Reader-Facing

- Decision: Keep operational maintainer commands out of `README.md` and place
  them in `AGENTS.md` and `docs/MIRRORING.md`.
- Rationale: The README should be clear and simple for readers landing on the
  public archive, while AI agents and future maintainers need more procedural
  instructions.
- Impact: `README.md` describes purpose, layout, licence, and the Pages URL.
  Maintainer commands and approval boundaries live in directive/process docs.

## 2026-07-06: Preserve WordPress Media Filenames and Bytes

- Decision: Store featured, inline, and linked WordPress media using the
  WordPress URL basename and direct response bytes wherever possible.
- Rationale: Filename fidelity and byte preservation keep media provenance
  obvious and preserve embedded metadata/EXIF without re-encoding.
- Impact: `make sync` records source filename, stored filename,
  filename-preserved status, and SHA-256 in asset manifests. `make validate`
  fails if WordPress media filenames are not preserved except for declared
  collision exceptions.

## 2026-07-06: Render AS141253 as a CSV-Backed Tabbed HTML Workbook

- Decision: Mirror the IPv6 Google Sheet as a standalone `workbook.html` with
  clickable tabs, generated from per-tab CSV files.
- Rationale: The repo needs a human-readable Google-Sheets-like workbook while
  keeping CSV as the easy-to-edit source format for future updates.
- Impact: `scripts/export-google-sheet.py` generates
  `data/sheets/as141253-ipv6-architecture-example/workbook.html`.
  `scripts/render-site.py` publishes the same workbook at
  `docs/sheets/as141253-ipv6-architecture-example/index.html`.

## 2026-07-06: Prefer Clean GitHub Pages Directory URLs

- Decision: Keep `docs/index.html` as the generated GitHub Pages entry file,
  but use clean directory URLs in human-facing navigation and root canonical
  metadata.
- Rationale: GitHub Pages publishes static files from the configured source
  folder, including `/docs` on a branch, and `index.html` is the entry file for
  the site. The public project URL is clearer and avoids duplicate-looking
  `index.html` links for readers.
- Evidence: GitHub's Pages documentation describes publishing from a branch
  folder such as `/docs` and creating a Pages site with an `index.html` entry
  file.
- Impact: `scripts/render-site.py` generates homepage links as `./`, nested
  archive-index links as `../../`, and the homepage canonical as
  `https://daryll-swer.github.io/daryllswer.com-archive/`. `make validate`
  fails if generated navigation regresses to visible `index.html` root links.

## 2026-08-17: Retain the Archive as a Dedicated Project Pages Site

- Decision: Keep the archive at
  `https://daryll-swer.github.io/daryllswer.com-archive/` and reserve the
  `daryll-swer.github.io` user-site namespace for a future account-level
  landing page.
- Rationale: The dedicated project URL retains the archive repository's clear
  identity and avoids a URL migration solely to occupy the account root.
- Impact: `scripts/render-site.py` emits `daryllswer.com – Archive` as the
  archive homepage browser and Open Graph title. Post and workbook titles,
  project URL, canonical paths, and relative navigation remain unchanged.

## 2026-08-17: Use Source-First Archive Discovery Fallback

- Decision: Keep DS-origin reader routes `noindex, follow` while the canonical
  DS site remains healthy, index the archive homepage as a distinct navigation
  surface, and promote eligible archive routes only after the existing bounded
  DS freeze threshold. Generate sitemap and archive-owned RSS from local data.
  The original project-subdirectory robots-file decision is superseded by the
  host-root scope correction on 2026-11-01.
- Rationale: This avoids competing with live canonical content while retaining
  a durable crawler-discoverable route when the source has failed for a long
  bounded period. A GitHub Pages archive cannot depend on a live WordPress RSS
  feed after source loss.
- External source exception: a rights-registry Swer Networks repost remains
  `noindex` and excluded from discovery until its registered external original
  independently reaches the same bounded frozen state. Availability recovery
  is owner-verified and manual, not inferred from a later successful request.
- Evidence: Google distinguishes XML sitemaps as complete URL discovery from
  RSS/Atom as recent-change discovery and recommends using both where useful:
  <https://developers.google.com/search/blog/2014/10/best-practices-for-xml-sitemaps-rssatom>.
  The Sitemap Protocol defines the optional truthful `lastmod` field:
  <https://www.sitemaps.org/protocol.html>.
- Impact: generated Pages URLs remain self-canonical. `archive-status.json`
  records separate archive SEO and external-source states; the renderer emits
  `sitemap.xml` and a ten-item local RSS feed according to
  eligibility. The homepage carries a public Google verification tag once,
  and `docs/SEO_RECOVERY.md` is the only supported return path to source
  priority.

## 2026-08-17: Use Allowlisted All-State Workflow Staging

- Decision: Stage the canonical-drift clean checkout with `git add -A -- .`,
  then enforce the existing strict changed-path allowlist before commit.
- Rationale: The source-first mode intentionally omits optional `docs/feed.xml`.
  Naming that absent path directly caused a healthy scheduled workflow to fail
  with Git exit `128`; a literal path list would also be brittle when a valid
  recovery removes the feed.
- Impact: The workflow supports permitted additions, modifications, and
  deletions without optional-file pathspec failures. Pre- and post-staging
  allowlist checks remain the boundary preventing unrelated paths from being
  committed. Validation and regression tests require this behaviour.

## 2026-07-06: Use Detection-First Canonical Drift Automation

- Decision: Add a weekly/manual GitHub Actions drift check that records drift
  state and reports, but does not silently rewrite mirrored article bundles.
- Rationale: daryllswer.com remains canonical while alive, but archive changes
  should stay reviewable because content/media changes can affect provenance,
  licensing, and long-term fidelity.
- Evidence: GitHub Actions supports scheduled and manually dispatched
  workflows, concurrency controls, job timeouts, and workflow disabling through
  documented UI/API paths.
- Impact: `.github/workflows/canonical-drift.yml` runs
  `scripts/check-canonical-drift.py`. Durable output lives in
  `archive-status.json` and `docs/CANONICAL_DRIFT.md`.

## 2026-07-06: Prefer Frozen-Archive Sentinel Over Workflow Self-Disabling

- Decision: If canonical failures persist, transition to `frozen_archive` in
  `archive-status.json` and make future scheduled checks no-op before any
  canonical network request.
- Rationale: A repo-visible sentinel avoids extra Actions API credentials,
  avoids fragile self-modifying workflow behaviour, and preserves the last known
  good public archive if the owner is unavailable and the canonical site dies.
- Impact: `scripts/check-canonical-drift.py` moves through
  `healthy`, `degraded`, `canonical_unavailable`, and `frozen_archive`.
  `frozen_archive` requires at least 8 consecutive failures over at least 30
  days.

## 2026-07-06: Model AS141253 IPv6 Data as a Prefix Containment Tree

- Decision: Generate a graph-theory proof of concept from the AS141253 CSV
  files as a rooted IPv6 prefix containment tree.
- Rationale: CIDR allocation hierarchy is naturally a parent/child containment
  tree when each child prefix has one most-specific containing supernet. That
  model is easier to inspect than a multi-sheet workbook and can be rendered as
  JSON and Graphviz DOT.
- Evidence: RFC 4291 defines IPv6 addressing architecture; RFC 5952 defines
  canonical text representation expectations; Python `ipaddress` provides
  IPv4/IPv6 network manipulation including containment operations; D3
  hierarchy, Cytoscape.js, Mermaid, and Graphviz were evaluated as possible
  visualisation paths.
- Impact: `scripts/ipv6_hierarchy.py` generates `cidr-hierarchy.json` and
  `cidr-hierarchy.dot` from CSV. The public reader route is now
  `visual.html`, which supersedes the earlier proof-of-concept HTML page.

## 2026-07-07: Self-Host Canonical Typography

- Decision: Use self-hosted Google Fonts WOFF2 files for the generated archive:
  `Poppins` for body/content text and `Raleway` for headings/titles.
- Rationale: The canonical WordPress CSS uses these families, and self-hosting
  keeps the archive readable if daryllswer.com or external runtime font loading
  disappears.
- Evidence: Public canonical CSS declares `Poppins` for body/form text and
  `Raleway` for headings. Google Fonts' public repository states that family
  directories carry their own licence files and that fonts can be self-hosted
  subject to those terms.
- Impact: Font source files, family OFL files, checksums, and provenance live in
  `assets/fonts/`; `make render-site` copies them to `docs/assets/fonts/`.
  `scripts/font_assets.py` centralises `@font-face` generation for the Pages
  theme, workbook, and IPv6 hierarchy views.

## 2026-07-07: Rewrite Archived Internal Post Links Locally

- Decision: Rewrite article-body links from canonical daryllswer.com post URLs
  to archive-local Markdown and Pages targets when the target post is mirrored.
- Rationale: The archive should remain navigable without sending readers back
  to WordPress for content that already exists in the repository.
- Impact: `scripts/sync-wordpress-posts.py` rewrites repository Markdown links
  to local `content/posts/.../index.md` targets; `scripts/render-site.py`
  rewrites generated Pages links to local `../<slug>/` routes. URL fragments are
  preserved, tracking query parameters are dropped, and non-archived canonical
  pages remain external.

## 2026-07-07: Preserve WordPress Section Anchor Compatibility

- Decision: Preserve WordPress heading IDs and emit non-`h-` alias anchors in
  generated Pages where needed.
- Rationale: WordPress commonly exposes both forms around headings, for example
  a heading ID `h-dns-and-loopback-addressing` plus a section link
  `#dns-and-loopback-addressing`. The archive must support links copied from
  canonical posts.
- Impact: `scripts/render-site.py` keeps stable heading IDs and inserts hidden
  alias anchors. `scripts/validate-mirror.py` checks generated local fragment
  links resolve to a target ID, excluding browser text-fragment links beginning
  with `#:~:text=`.

## 2026-07-07: Expose Human-Clickable Section Permalinks

- Decision: Generated article headings expose shareable controls: heading text
  links to its own fragment, a visible `#` permalink updates the address bar,
  and a progressive-enhancement `Copy` button copies the full section URL.
- Rationale: HTML fragments are the standard durable mechanism for linking to
  specific document sections, but hidden IDs alone are not discoverable to
  human readers.
- Evidence: The HTML standard defines `id` values as unique identifiers usable
  for document fragments; MDN documents `a href="#section-id"` links to a
  heading with a matching ID; WCAG technique ARIA8 documents descriptive
  accessible names for short/repeated link text.
- Impact: `scripts/render-site.py` emits heading title links, visible permalink
  anchors, and copy buttons. `scripts/validate-mirror.py` validates these
  controls in generated article pages.

## 2026-07-07: Keep Third-Party Documents External By Default

- Decision: Do not mirror third-party documents, PDFs, downloads, or external
  artefacts by default. Keep them as outbound links unless the owner explicitly
  approves mirroring a specific artefact.
- Rationale: Third-party artefacts are not assumed covered by the repository
  content licence and should not be silently copied into the public archive.
- Impact: `scripts/check-canonical-drift.py` tracks WordPress-uploaded image
  media drift, but ignores linked document/download artefacts such as PDFs.
  `docs/CANONICAL_DRIFT.md` no longer reports the linked A10 PDF as
  mirror-required drift.
