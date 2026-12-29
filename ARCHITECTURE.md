# Architecture

## Purpose

This repository is a public archive of published daryllswer.com content. It is
not the publishing source of truth; WordPress remains canonical.

## Boundaries

### Durable Handoff

The human-first README links to the reader site before the logo and keeps
agent instructions to a short final pointer. `AGENTS.md` defines the recovery
reading order; `PLANS.md` owns current work/owner follow-ups and
`IMPLEMENTATION_STATUS.md` owns observed delivery evidence. Past checkpoints
live under `docs/history/` and are not current authorisation. See
[fresh-checkout procedures](docs/HANDOFF.md). Recovery must not require a
previous chat, worker identity or temporary environment.

### Archive Boundaries

- Public inputs only: WordPress REST API, sitemap/RSS, canonical HTML, media
  URLs, and public Google Sheet exports.
- WordPress REST is authoritative for the archived published-post set; sitemap
  and RSS are secondary cross-checks. The BGP Router ID republication is a
  documented source-sitemap exception; it does not change GitHub Pages SEO.
  Any other archive URL absent from the post sitemap remains validation drift.
- No private admin exports, backend access, database dumps, cookies, browser
  state, or credentials.
- Generated content is deterministic enough to re-run and compare.
- The archive remains a GitHub Pages project site at
  `https://daryll-swer.github.io/daryllswer.com-archive/`; the account-level
  `daryll-swer.github.io` user-site namespace is intentionally reserved for a
  future landing page. The generated archive homepage title and Open Graph
  title are `daryllswer.com – Archive`; article and workbook titles remain
  descriptive to their content.

## Per-Post Rights

- Daryll Swer-owned article text, original media and supporting content are
  copyright 2026 Daryll Swer, all rights reserved. The proprietary content
  notice controls that material; MIT remains confined to repository tooling.
  Third-party material retains its separate attribution and applicable terms.
- `content/rights-registry.json` records explicit ownership exceptions by
  immutable WordPress ID. Every post's `metadata.json` contains its resolved
  `rights` object, derived from the default policy or its matching registry
  entry. Swer Networks remains the holder of the BGP Router ID article text.
- Source-rights filtering removes source-site declarations from stored
  captures and records generic transformation evidence without removed text.
  Stored-file hashes describe the filtered capture; raw canonical fingerprints
  remain distinct for drift detection. Markdown and Pages expose one applicable
  rights notice per article without duplicate Swer Networks notices.
- Registry-marked proprietary reposts preserve their source-visible rights
  notice and original-publication link. The archive does not inject duplicate
  notices or inherit DS/SN canonical, robots, or Open Graph URL directives;
  generated Pages retains its own archive-local metadata.
- A registry-marked external original may explicitly opt into fallback
  discovery. Its independent availability state is recorded by immutable post
  ID and never inferred from daryllswer.com health. A healthy external source
  keeps its archive repost `noindex`; only that source's separately frozen
  state can make its archive route eligible in archive-discovery mode.
- If a registry-marked post is safely retired, reconciliation removes its
  registry entry and any matching external-source state in the same
  transactional current-tree mutation as the bundle, manifest, and status
  update; a failed mutation restores all of them.

## Repository Identity Assets

- `assets/readme/13_DS_Logo_Dark_Mode_SEO.png` is the owner-provided,
  byte-preserved proprietary logo used as the repository README header.
- `assets/brand/01_DS_Favicon_Dark_Mode.png` is the owner-provided,
  byte-preserved proprietary favicon source. Its controlled 512 px derivative
  is stored under `assets/brand/derivatives/`; `scripts/render-site.py` copies
  that approved byte sequence into `docs/assets/brand/` for the generated
  Pages header and browser icon, avoiding both excessive browser decoding and
  encoder-dependent Pages churn.
- Their SHA-256 checksums and byte-preserved provenance are recorded in
  `assets/readme/ASSET_PROVENANCE.md`, `assets/readme/manifest.json`, and
  `assets/brand/ASSET_PROVENANCE.md`, and `assets/brand/manifest.json`; their
  controlling legal notice is
  `LICENSES/DARYLL-SWER-PROPRIETARY-ASSET-NOTICE.txt`.
- They are not mirrored WordPress content, third-party media, MIT tooling, or
  proprietary archive article content. Future tooling must not rename,
  re-encode, redistribute, or apply an open licence to the source assets. The
  only permitted generated derivative is the documented 512 px Pages favicon;
  its manifest records both master and derivative checksums. A changed master
  refreshes it through `scripts/prepare-brand-favicon.py`, while ordinary
  renders never re-encode it.

## Data Flow

```mermaid
flowchart LR
  WP["WordPress public REST/API"] --> Sync["sync-wordpress-posts.py"]
  HTML["Canonical public HTML"] --> Sync
  Media["Public media URLs"] --> Sync
  Sheet["Published Google Sheet"] --> SheetExport["export-google-sheet.py"]
  Sync --> Posts["content/posts/..."]
  SheetExport --> Sheets["data/sheets/..."]
  Posts --> Manifest["archive-manifest.json"]
  Sheets --> Manifest
  Posts --> Site["render-site.py"]
  Sheets --> Site
  Manifest --> Site
  Site --> Pages["docs/ GitHub Pages site"]
  Manifest --> Validate["validate-mirror.py"]
  Pages --> Validate
  Manifest --> Drift["check-canonical-drift.py"]
  WP --> Drift
  Drift --> Status["archive-status.json"]
  Drift --> DriftReport["docs/CANONICAL_DRIFT.md"]
  Rights["content/rights-registry.json"] --> SourceHealth["external-original monitor"]
  SourceHealth --> Status
  Status --> Site
  Site --> Discovery["sitemap.xml, conditional feed.xml"]
```

## Rendered Site

- `content/posts/...` and `data/sheets/...` remain the archive source of truth.
- The current capture determines which references exist. Stored-file hashes
  bind the filtered article, REST record, canonical page and Markdown to
  their metadata; the independent raw content fingerprint drives drift.
  Conversion checks derive their expectations from that revision. Archive
  policy, not the presence of a particular article, defines the supported
  sheet mapping, rights rules and allowed HTML.
- `scripts/render-site.py` generates the public HTML site into `docs/`.
  A validated revision is packaged and published through an explicit GitHub
  Pages artefact workflow, not an implicit branch-push build.
- `docs/index.html` is the public article index with title, excerpt, taxonomy,
  date, and featured image for each mirrored post.
- `docs/posts/<slug>/index.html` is the human-readable article page generated
  from the preserved WordPress-rendered article HTML, with localised images,
  internal archive links, responsive figure styling, stable section anchors,
  and embed fallback links.
- Canonical HTML is untrusted input. A maintained allowlist sanitiser defines
  reader elements, attributes, URL schemes, colour styles and reviewed embed
  providers. Reader HTML and RSS share that boundary; source evidence is not
  silently replaced by sanitised reader output. Published source HTML receives
  separate restrictive containment.
- Reader routes provide keyboard-visible skip links and focus treatment.
  Wide technical tables/code use bounded scroll regions rather than hiding
  page overflow. Reflow, text resizing, keyboard access, print and no-script
  use are verification targets, not a claim of complete WCAG conformance.
- The generated Pages theme self-hosts `Poppins` for body/content text and
  `Raleway` for headings/titles from `assets/fonts/`, with generated copies
  under `docs/assets/fonts/`. The font files are third-party OFL artefacts with
  family-specific provenance and checksums.
- The generated Pages theme includes the WordPress preset colour variables and
  class mappings needed by preserved article-body inline colour markup, such as
  `has-inline-color`, `has-vivid-red-color`,
  `has-luminous-vivid-orange-color`, and
  `has-luminous-vivid-amber-color`.
- The generated Pages theme must remain mobile-safe: page-level horizontal
  overflow is avoided with mobile viewport metadata, `min-width: 0` grid/flex
  children, bounded media, and explicit scroll containers for wide code/table
  content.
- `docs/sheets/as141253-ipv6-architecture-example/index.html` is the generated
  tabbed HTML workbook for the AS141253 sheet. It is rendered from repository
  CSV files, uses the same archive typography, and keeps adjacent ODS, CSV,
  CSVW, and Google HTML snapshots for editing/provenance.
- `docs/sheets/as141253-ipv6-architecture-example/visual.html` is the sole
  human-facing AS141253 IPv6 visual model. It renders the complete
  CSV-derived containment hierarchy with native `details`/`summary` controls.
  Every hierarchy disclosure is closed on fresh load: generated hierarchy
  `details` elements must not carry `open`. Reserved sibling groups with two
  or more exact leaf prefixes are collapsed into count/range summaries;
  reserved nodes with descendants remain branches. Singleton
  reserved allocations sharing a direct hierarchy parent are static leaves in
  one responsive card grid, after allocated child branches and before
  multi-prefix reserve ranges. Both retain the exact prefix details. A
  single small inline progressive-enhancement script reveals initially hidden
  `Expand all` and `Collapse all` buttons; it does not open disclosures at
  load and only toggles non-leaf hierarchy nodes and multi-prefix reserved
  groups. Native
  disclosure controls remain usable without JavaScript, and no external or
  unrelated legacy script is emitted. The final hierarchy section suppresses
  the generic section divider, and its toolbar sits inside the hierarchy frame
  so the visual has no duplicate top rule or avoidable footer gap.
- `data/sheets/as141253-ipv6-architecture-example/cidr-hierarchy.json` and
  `.dot` are derived developer/AI artefacts. They preserve the CSV-derived
  IPv6 containment graph for audit and external tooling; no separate public
  CIDR hierarchy HTML page is generated.
- Historical visual-design material is retained only as a developer/AI
  reference under `data/sheets/as141253-ipv6-architecture-example/legacy-visual-models/`.
  The render pipeline excludes that directory and produces no legacy visual
  pages or navigation under `docs/`, so GitHub Pages cannot serve those routes.
- The public AS141253 hierarchy page must remain responsive across phone,
  tablet, desktop, and wide-display viewport classes. The page itself must not
  introduce horizontal overflow. The responsive support matrix includes the
  WCAG 320 CSS px reflow floor, common phone widths, common framework
  breakpoints, boundary-adjacent widths, desktop widths, and wide displays:
  320, 360, 390, 430, 479/480, 575/576, 599/600, 639/640, 759/760, 767/768,
  899/900, 979/980, 991/992, 1023/1024, 1199/1200, 1279/1280, 1366,
  1399/1400, 1439/1440, 1535/1536, 1599/1600, 1919/1920, and 2560 CSS px.
- Human-facing navigation and canonical URLs use clean directory URLs such as
  `https://daryll-swer.github.io/daryllswer.com-archive/`. The physical
  `docs/index.html` file remains the GitHub Pages entry point and generated
  artefact, not the preferred public link.

### Source-First Archive SEO

- The archive owns its Pages metadata. Every generated reader page has a
  GitHub Pages-local canonical URL and Open Graph URL; DS/SN canonical tags,
  robots directives, and Open Graph URLs are never inherited.
- The initial SEO mode is `source_primary`: the archive homepage is indexable
  as archive navigation, while article reader pages, the workbook, and the
  primary IPv6 visual use `noindex, follow`. Raw source snapshots and
  non-reader HTML artefacts always use `noindex, nofollow`. Canonical snapshot
  source remains preserved under `data/`; the Pages copy additionally strips
  executable refresh/base directives and injects a restrictive CSP so an
  upstream application fallback cannot redirect an archive visitor away.
- `archive_discovery` begins only when the separate DS health state reaches
  `frozen_archive` after eight failures spanning at least 30 days. It does not
  automatically revert after later HTTP success. Eligible archive reader
  routes then become indexable, and the renderer produces an archive sitemap
  and local RSS feed.
- The sitemap contains only the homepage in `source_primary`. In
  `archive_discovery`, it additionally includes eligible posts, the workbook
  landing page, and the primary IPv6 visual with truthful modification dates.
  It excludes assets, source snapshots, validation reports, retired routes,
  legacy references, and still-healthy external-original reposts.
- The archive-generated RSS 2.0 feed exists only in `archive_discovery`. It
  is generated from local archive data, never copied from the live WordPress
  feed, and provides the ten most recently published eligible posts with
  archive-local URLs and stable immutable-ID GUIDs. It deliberately excludes
  WordPress comments and source-domain SEO metadata.
- No project-subdirectory `robots.txt` is generated: crawlers use the host-root
  file, which this project does not control. Reader-level robots metadata
  remains effective. Navigation links to the absolute XML sitemap, submitted
  directly through Search Console. The generated homepage carries the public
  verification token once; it is archive configuration, not a credential.
- External originals recorded in the rights registry are monitored weekly only
  while active. Their state is `healthy`, `degraded`, `source_unavailable`, or
  `frozen_source`. DNS, TLS, network, `404`/`410`, and persistent server
  failures may advance failure state; `401`, `403`, `429`, and unexpected-host
  redirects block promotion and require review. Malformed responses and
  internal software errors also cannot advance the freeze sequence. Once frozen, a source is not
  requested again unless an owner explicitly invokes the documented recovery
  path.
- A positive HTTP response does not automatically restore source priority or
  `noindex`. Recovery requires a maintainer to verify owner control and use
  the manual procedure in `docs/SEO_RECOVERY.md`; this avoids treating a
  restored, redirected, or hijacked endpoint as authoritative automatically.

## Dependency Security Trial

The public [security trial](docs/MIRRORING.md#security-update-dry-run)
observes completed pip PR checks. The ordinary read-only CI job records
the actual test merge and PR number before installing PR dependencies.
A separate read-only `workflow_run` checks out just the evaluator from
the default branch. It consumes GitHub API data, not code, caches, logs or
artefacts from the PR. It has no merge path or activation switch.

Eligibility needs both the signed Dependabot security group and independent
version evidence. Compare complete root trees, replace only the selected pin
and hash stanza, and bind the result to the verified PR, CI attempt, tested
merge parents and current main. GitHub and PyPI are trust dependencies;
file hashes establish agreement with the registry, not that a package is
safe to execute. Missing or inconsistent evidence cannot qualify.

## Canonical Drift Automation

- `.github/workflows/canonical-drift.yml` runs a low-frequency weekly check and
  supports manual `workflow_dispatch`.
- `scripts/check-canonical-drift.py` uses the public WordPress REST index,
  approved public image URLs and local archive manifests. It checks for new, missing/unlisted, relocated,
  modified, featured-image, and WordPress-uploaded image-media drift by
  immutable WordPress post ID where possible.
- Third-party documents, PDFs, downloads, and external artefacts are not
  mirror-required drift. They remain outbound links unless the owner explicitly
  approves mirroring a specific artefact.
- The automation records drift in `docs/CANONICAL_DRIFT.md` and durable state
  in `archive-status.json`. A separate reconciliation path mirrors every
  verified changed existing post as one atomic batch, may add one new/restored
  post in that batch, or retires one independently verified missing post.
- The workflow has a 25 minute timeout and a concurrency group so overlapping
  scheduled/manual runs cannot pile up. It prepares the controlled favicon on
  every run but renders Pages only after a content, brand-master, archive SEO,
  sitemap, or feed eligibility change.
- The workflow commits only allowlisted reconciliation paths: drift status and
  report, the archive manifest, affected post bundles, and regenerated Pages
  output. It uses root-scoped all-state staging so permitted additions,
  modifications, and deletions are handled even when optional generated files
  such as `docs/feed.xml` are absent. Strict path allowlists run both before
  and after staging, and fail before commit for every unexpected path.
  Registry edits require the exact removal of the verified retired post's
  entry, checked against the workflow plan and base revision both before and
  after staging. Temporary action plans remain outside the working tree.
- CPython 3.12 dependencies are version-locked with hashes and installed with
  hash verification on clean runners. Actions are pinned to full commit SHAs.
  Dependency updates are reviewable PRs, not automatically merged changes.
- Push/PR CI has read-only repository permissions and runs regression tests,
  compilation, declared-dialect JSON Schema validation, offline integrity,
  safety scanning and deterministic generation in an isolated checkout.
  CI and the Pages build share repository verification targets, but run them
  independently against their own exact revisions.
- Repository-write, Pages build and deployment permissions are separated.
  Maintainer pushes and reconciled bot revisions use the same validated Pages
  path. The serialised workflow checks current main before checkout, before
  artefact upload and immediately before deployment. The deploy job does not
  check out the repository. Only a confirmed fast-forward of main is a
  non-failing skip; missing or invalid evidence and unexpected history fail
  closed. An overall successful run with skipped deployment is not evidence
  that the revision went live. Successful deployment evidence is
  independent of reconciliation success, so a failed publication can retry
  even when a later monitor run changes no content.
  A successful canonical workflow triggers a fresh deployment workflow via
  `workflow_run`, rather than passing a newer checkout to a reusable run with
  an older event SHA. The new run validates its own `github.sha` against main,
  so Pages deployment provenance identifies the actual published revision.
  Only successful main-branch runs from this repository qualify; no upstream
  workflow artefacts are trusted or downloaded.
- Official GitHub Actions documentation supports scheduled and manual triggers,
  workflow concurrency, timeout controls, and workflow disabling. This repo
  still uses a sentinel/no-op pattern instead of self-disabling because it
  avoids extra API credentials and keeps the archive state visible in Git.

### Failure State Model

- `healthy`: canonical REST is reachable and checked.
- `degraded`: one or two consecutive canonical failures occurred. Existing
  archive content remains untouched.
- `canonical_unavailable`: three or more consecutive canonical failures
  occurred.
- `frozen_archive`: eight qualifying failures across at least 30 days occurred.
  Future scheduled checks no-op before making any canonical network request.

The frozen state is intended for owner-unavailable futures: DNS expiry, TLS
failure, WordPress death, hosting loss, or a possibly hijacked canonical
surface must not cause archive deletion. Access restrictions, unexpected-host
redirects, invalid payloads and software defects are blocked observations,
not proof of source loss. They never advance automatic freeze.

The archive SEO mode is separate: it begins at `source_primary`, transitions
once to `archive_discovery` when DS freezes, and can return only through the
documented owner-verified manual recovery procedure. An external original has
its own independent failure sequence, so a DS freeze cannot promote a Swer
Networks repost while its registered original remains active.

### Content Reconciliation Model

- Health state and content reconciliation are separate. A failed canonical
  request can update only the health state; it cannot create or execute a
  retirement plan.
- Offline archive integrity and live comparison are separate checks. Offline
  integrity is mandatory for every monitoring commit. Live differences are
  reported honestly; a recognised pending retirement must not prevent its
  first confirmation from being persisted. Unknown differences block content
  mutation, not preservation of monitoring evidence.
- A post is a retirement candidate only when its immutable WordPress ID is
  absent from a fresh healthy REST collection. A same-ID URL or slug change is
  relocation, not deletion.
- Retirement requires exactly one missing archived post, no concurrent new or
  relocated post, a live count exactly one lower than the archive count, two
  compatible healthy observations at least seven days apart, and direct REST
  item plus canonical URL responses of `404` or `410`.
- A pending retirement candidate forces a fresh REST collection fetch; a
  conditional `304` cannot count as a confirmation.
- The candidate record is temporary. Successful reconciliation removes the
  current-tree post bundle, its media and evidence, its archive-manifest entry,
  and generated Pages output, then clears per-post candidate data. Git history
  is deliberately retained.
- At most one newly detected public post is mirrored in one scheduled run.
  A restored post follows the same new-post path. Every detected existing-post
  change is included in the same staging batch; any failed target rolls the
  whole batch back and nothing is published.
- Same-ID URL/slug changes remain relocation reports, not automatic updates or
  deletions. Missing/relocated anomalies block a synchronisation batch.
- Source URL spelling is preserved in plans, metadata and rights provenance;
  only identity comparison ignores trailing path slashes. Scheme, host, other
  path, query and fragment differences remain significant. Expected staged
  rights use the identity-verified staged canonical URL and independent
  policy/registry data, with exact comparison of the full rights object.
- All bundles store a canonical rendered-content checksum before archive CTA
  filtering. A clean healthy comparison backfills the baseline for legacy
  bundles once, supporting content-fingerprint comparison without treating
  deliberate archive filtering as recurring drift.
- Weekly media auditing also compares full response SHA-256 hashes for every
  distinct already archived approved HTTPS image URL, including after REST
  `304`. Shared URLs map to all affected posts. Bounds are two downloads,
  20-second requests, 32 MiB/file, 256 MiB/audit and a 15-minute deadline.
  Reviewed raster limits are 128 million cumulative frame pixels, 16,384 pixels
  per axis and 1,000 frames; the existing largest diagram is 113.94 megapixels.
  The sole external-image exception is the already archived RIPE IPv6 chart
  URL, not arbitrary third-party downloads. Request representation headers
  match the synchroniser to avoid format-negotiation-induced false drift.
  Redirects stay on the approved host; invalid/unsafe images, restrictions
  and incomplete downloads fail closed without advancing source freeze.
  Full validation and hashing run inside the bounded request worker; only a
  digest and byte count cross the process boundary after success. Local audit
  hashes are streamed and reused within the audit, not across runs.
- The synchroniser's optional dimension probe and the weekly audit share
  [one raster format list](scripts/image_formats.py). Pass it to Pillow
  before opening the input. The probe leaves dimensions unknown for other
  formats; it does not rewrite bytes or substitute for full audit validation.
  Brand preparation and verification use only the PNG decoder. These paths
  need no Pillow ImageMath operations.
- Version-3 action plans carry asset paths and old/new hashes. Media-only
  changes join the atomic staging batch; identity/content and downloaded
  hashes must still match before replacement. Media drift cannot authorise
  retirement. Frozen sources are never polled for media.
- `archive_media_updated_at` records successful media changes separately from
  canonical publication/modification dates. Discovery sitemap/RSS freshness
  includes it; unchanged audits do not rewrite post content or timestamps.
  Cache revalidation requests cannot prove unseen origin freshness: only the
  bytes actually served are compared.
- Historical Markdown links that prove a target was once mirrored retain a
  local Pages route after retirement. It is intentionally unavailable until a
  later restoration is mirrored; unrelated canonical pages are never
  localised.

## Preservation and Continuity

- A manually requested export packages a specified clean approved commit in a
  BagIt-compatible layout outside this repository. SHA-256 payload/tag
  manifests, source revision, format version, toolchain information and
  offline serving/rebuild instructions accompany the committed archive.
- Export excludes Git internals, credentials, caches and private operational
  material. It includes only current-tree content at that commit, not retired
  bundles recovered from history. Verification checks every packaged file and
  a fresh extracted copy before reporting success.
- External hyperlinks and third-party embeds are references, not preserved
  media. WARC capture remains deferred.
- The approved private backup target is
  `daryll-swer/daryllswer.com-archive-backup`. It stores a verified BagIt
  package under `snapshot/`, without original development history. Earlier
  snapshots remain in its own Git history, with no automatic pruning.
- Pinned trusted tooling reads a separate public source checkout. The current
  main SHA must have successful validated Pages deployment evidence before
  becoming a snapshot. Fetched source scripts/workflows are never executed;
  copied workflows remain inert beneath `snapshot/data/`.
- Publication independently compares payload files/bytes to the verified source
  commit using anonymous temporary bare Git objects. The complete staged index
  must then match the verified snapshot, not merely use an allowed path prefix.
- Private preparation is read-only; publication is a separate narrowly
  write-scoped job with path and package validation. Tuesday 04:17 UTC refresh
  operates permanently within GitHub's free tier, with no payment method.
  Paid upgrades, purchased capacity, overage and payment-method recovery steps
  are prohibited. Failed/blocked/no-change runs preserve the last snapshot;
  only the next normal weekly schedule retries, even across multiple blocked
  weeks. No paid fallback or accelerated retry loop is allowed.
- The existing `BACKUP_ZERO_PAID_OVERAGE_VERIFIED` guard records the approved
  operating basis; it is not continuous billing inspection. Its name/value
  and the separately pinned trusted tooling remain unchanged by this policy.
- This is separate-repository protection, not provider/account independence.
  A GitHub-wide outage or loss of the same account can affect both copies.
- GitHub is the only scheduler and hosting provider selected for this phase.
  Scheduled jobs can be delayed or disabled after repository inactivity;
  no independent monitor exists. No empty keepalive commits are manufactured.
  Maintainers must inspect workflow and deployment evidence separately and
  follow missed-run guidance in `docs/MIRRORING.md`.
- Free-tier-only operation supports unattended preservation but cannot
  guarantee perpetual GitHub availability, free allowances, scheduling or
  account continuity. These limitations do not authorise paid recovery.

## Invariants

- Every mirrored post has a canonical URL, source REST snapshot, source HTML
  snapshot, Markdown body, metadata JSON, and asset manifest.
- Generated article bodies exclude donation/support CTAs and `/donation/`
  links as site-operational content.
- Every local image reference in Markdown points to an existing local file.
- Mirrored article body links to archived daryllswer.com posts are rewritten to
  archive-local targets. Generated Pages links use local post routes and
  Markdown links use local `content/posts/.../index.md` targets.
- Cross-post fragments are preserved. WordPress heading IDs such as
  `h-dns-and-loopback-addressing` are preserved on headings, and matching
  non-`h-` alias anchors such as `dns-and-loopback-addressing` are emitted when
  needed so canonical section links still land correctly.
- WordPress inline colour classes in article source HTML must survive into
  generated Pages article HTML, and `docs/assets/theme.css` must style the
  corresponding WordPress preset colour classes.
- Generated article headings with IDs expose human-shareable controls: the
  heading text links to its own fragment, a visible permalink link updates the
  browser address bar, and a progressive-enhancement copy button copies the
  full section URL when the Clipboard API is available.
- Every downloaded WordPress media asset preserves the WordPress URL basename
  and direct response bytes wherever possible. This preserves embedded image
  metadata/EXIF because the archive does not re-encode media files. Any
  filename collision exception must be recorded in the asset manifest.
- Third-party documents, PDFs, downloads, and external artefacts are preserved
  as outbound hyperlinks with provenance; they are not assumed to be covered by
  the archive content licence and are not mirrored by default.
- Every downloaded asset has a source URL, source filename, stored filename,
  filename-preserved flag, and SHA-256 checksum.
- Spreadsheet CSV files remain diffable; `workbook.html`/Pages sheet output is
  generated from those CSV files; ODS remains the styled editable open
  artefact.
- The AS141253 CIDR hierarchy is derived from CSV, not manually maintained.
  Parent/child edges must be calculated using IPv6 prefix containment. The
  generated JSON and DOT checksums are recorded in the sheet manifest.
- The AS141253 public visual model is generated from CSV/hierarchy data, not
  hand-authored. `visual.html` is the only reader path and renders the full
  hierarchy through native disclosure controls. CSV `Notes` values remain
  first-class metadata; all hierarchy disclosures must be closed on fresh
  load, and reserved prefixes must not disappear. A reserved allocation is an
  expandable summary only when it represents multiple exact prefixes; singleton
  leaves sharing a direct parent render together in a responsive card grid.
  Historical design logic is
  explicitly non-Pages reference material. The public page must keep
  page-level width bounded at common phone, tablet, desktop, and wide-display
  viewports.
- Spreadsheet CSV exports are normalised to LF line endings for stable Git
  diffs; generated HTML artefacts strip trailing line whitespace; ODS remains a
  binary artefact.
- GitHub Pages output is generated, not hand-authored; rerun
  `make render-site` after sync/content changes.
- GitHub Pages output must not expose redundant `index.html` links in visible
  navigation or root canonical metadata when an equivalent clean directory URL
  exists.
- GitHub Pages output must not point article media back to
  `www.daryllswer.com/wp-content/uploads/` when a local archive copy exists.
- GitHub Pages article bodies must not retain external
  `https://www.daryllswer.com/<archived-post-slug>/` links when the target post
  is mirrored locally. Intentional canonical source footers and the canonical
  site navigation link remain external by design.
- Every generated local `#fragment` article-body link must resolve to a target
  element ID, except browser text-fragment links beginning with `#:~:text=`.
- Generated public pages must not introduce page-level horizontal overflow at
  common mobile widths. Wide article code/table/sheet content may scroll inside
  its own explicit container instead of widening the page.
- Remote destructive GitHub actions are outside normal script behaviour.
