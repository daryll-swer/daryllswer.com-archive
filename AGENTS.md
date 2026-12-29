# Repository Instructions for Codex

## Start Here

This repository, not a previous chat or worker session, is the recovery source.

1. Read this file, then [PLANS.md](PLANS.md) for the active objective and single
   current owner-action list, and [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md)
   for implementation and verification evidence.
2. Read relevant [architecture](ARCHITECTURE.md), [decisions](docs/DECISIONS.md)
   and [escalation rules](ESCALATION.md). Use [maintenance](docs/MIRRORING.md),
   [preservation](docs/PRESERVATION.md) and [source recovery](docs/SEO_RECOVERY.md)
   for operational procedures. `docs/history/` contains superseded checkpoints,
   not current work instructions or renewed permission.
3. Follow [fresh-checkout verification](docs/HANDOFF.md). Inspect the branch,
   working-tree changes, local/remote revisions and workflow evidence before
   editing. Preserve unrelated work. A previous test pass is not a current
   verification; successful reconciliation is not proof of Pages deployment.
4. Record material progress, checks, unresolved risks and the exact next action
   in the root plan/ledger before handing off. Record project policy and
   operational evidence only. Do not store personal prompts, credentials,
   internal session identifiers, worker assignments, temporary runtime paths
   or private account evidence.

The active plan owns what comes next; the ledger owns observed results;
architecture/decisions own enduring design. Keep these documents concise and
linked. Do not require a particular previous agent, model or chat to resume.
Verify available tools and authorisation afresh; never infer ongoing authority
for consequential actions from historical approvals. Human-first README copy
must remain brief, with the labelled archive URL before the logo and only a
short agent pointer at the bottom.

## Source of Truth

- daryllswer.com is canonical. This repository is a public mirror/archive.
- Use public WordPress REST API, sitemap/RSS, canonical HTML, and public export
  URLs first.
- Do not use private WordPress admin exports, database access, SSH backend
  access, cookies, browser profiles, or credentials unless the owner explicitly
  approves that exact action.

## Content Rules

- Validate conversions against the complete saved capture, manifest and
  applicable policy. Do not require an article to keep an optional link,
  embed, wording or layout. Use controlled fixtures for specific examples;
  pair accepted source changes with checks that reject broken conversions.
  Missing or inconsistent evidence is not an editorial removal.
- Do not rewrite article meaning or silently improve prose.
- Preserve canonical URLs, publication dates, modified dates, source snapshots,
  featured images, inline images, outbound links, and artefact provenance.
- Exclude WordPress site chrome by default: sidebar, footer, search widgets,
  subscription UI, theme navigation, and unrelated layout wrappers.
- Exclude donation/support CTAs and `/donation/` article links from archive
  article bodies. They are site-operational content, not durable article
  content.
- Exclude sponsor/ad/trial lead CTAs from archive article bodies when they are
  operational promotion rather than durable article substance.
- Convert same-article numbered reference links away from WordPress
  `#h-references` anchors. Prefer linking each number directly to the matching
  source URL in that post's References list.
- Convert article-body links to mirrored daryllswer.com posts to archive-local
  links. Preserve section fragments and keep non-archived canonical pages
  external unless a deliberate archive-local replacement exists.
- Preserve WordPress heading IDs and generated alias anchors so local section
  links work in GitHub Pages.
- Preserve WordPress inline colour markup and generated Pages colour styling
  for article-body text/characters, including `has-inline-color` and
  WordPress preset classes such as `has-vivid-red-color`.
- Generated article headings must expose shareable section links: heading text
  should link to its own fragment, and generated Pages should provide visible
  permalink/copy-link controls with accessible names.
- Convert WordPress-uploaded image media links to local archived assets
  whenever the linked image is mirrored into the repository.
- Do not mirror third-party documents, PDFs, downloads, or external artefacts
  by default. Keep them as outbound hyperlinks with provenance unless the owner
  explicitly approves mirroring that exact artefact.
- Convert unsupported embedded media in Markdown to durable outbound links. The
  generated GitHub Pages site may render richer embed wrappers with fallback
  links.
- Treat comments as out of scope unless the owner explicitly asks for them.
- Daryll Swer-owned mirrored article text, media and supporting content are
  copyright 2026 Daryll Swer, all rights reserved, under the repository's
  proprietary content notice. Resolve rights metadata for every post; retain
  `content/rights-registry.json` as the source of explicit ownership exceptions.
  Preserve Swer Networks' proprietary rights and original-publication link,
  and all applicable third-party rights/attribution. Never infer content rights
  from source-site chrome or apply the MIT tooling licence to article content.
  Record source-rights filtering without storing removed wording, and keep raw
  canonical fingerprints distinct from stored-file checksums. A verified
  retirement removes any matching registry entry transactionally with its
  current-tree bundle. Rights policy does not change DS/SN SEO independence.
- Archive SEO is source-first. In `source_primary`, only the archive homepage
  is indexable; reader routes use archive-local canonical/Open Graph metadata
  plus `noindex, follow`. `archive_discovery` is a non-reverting fallback
  entered only after DS reaches `frozen_archive`. A registry-marked external
  original must independently reach `frozen_source` before its repost can be
  indexable. Never inherit DS/SN robots, canonical, or Open Graph metadata;
  use `docs/SEO_RECOVERY.md` for any manual recovery.

## Public Repository Safety

- Do not commit tokens, passwords, cookies, private notes, private comments,
  private exports, local database files, browser/session state, or local-only
  operational state.
- Run `make validate` and `make scan-secrets` before final reporting or any
  proposed commit/push.
- `make validate` is offline integrity, not a claim of live source equality.
  Run `make validate-live` separately when live comparison is needed. Source
  restrictions, invalid responses and internal errors must never count towards
  automatic source freeze. Preserve monitoring evidence without weakening
  reconciliation gates.
- Same-URL media audits compare served bytes with archived SHA-256 hashes;
  cache validators alone are insufficient. Keep approved-host, redirect,
  image, byte, concurrency and deadline limits. Incomplete media audits never
  authorise mutation/retirement or advance source freeze. Preserve original
  dates and exact accepted bytes; record archive media freshness separately.
- Private backups execute separately pinned trusted tooling, never scripts
  from a newly fetched snapshot. Require exact-revision validated Pages
  evidence, full package verification and a verified zero-paid-overage guard
  before private scheduling. Failed runs retain the last good snapshot; no
  automatic pruning, original-history copying or force publication.
- No payment method may be added for this archive or its backup operation.
  Operation must remain within GitHub's free tier. Do not purchase capacity,
  enable paid overage, upgrade to a paid plan, or request payment-method setup
  as a recovery step. These are permanent unattended-preservation constraints.
  Allowance exhaustion retains the last verified snapshot and permits only
  the next normal weekly attempt, even if several attempts remain blocked.
  No accelerated retries, paid fallback or manufactured keepalive commits.
  The existing backup guard records the approved operating basis; it does not
  continuously inspect billing configuration or guarantee perpetual service.
- Treat archived source HTML as untrusted. Reader HTML/RSS must pass the
  explicit sanitiser policy; source evidence and contained Pages copies are
  separate artefacts. Do not bypass safety checks to preserve active markup.
- Publish through the validated Pages artefact workflow and verify the deployed
  revision separately from reconciliation. Keep Actions SHA-pinned and Python
  dependencies hash-locked; dependency PRs require review.
- [Security update trial](docs/MIRRORING.md#security-update-dry-run) is
  report-only. A successful job is not eligibility, approval or permission
  to merge. Do not enable automated writes without verified regression and
  genuine eligible live evidence plus a separately reviewed activation.
  Never run PR code in the decision job or patch a preservation snapshot.
- Run `make render-site` after sync changes that affect public article
  rendering, site navigation, copied media, or spreadsheet artefact links.
- Remote destructive GitHub actions require explicit owner confirmation:
  deletion, force-push, replacing default branch, changing visibility, or
  creating a replacement repo.

## Maintainer Commands

```sh
make sync
make render-site
make validate
make validate-live
make scan-secrets
make check-drift
make check-rights-sources
make render-preview
```

The scripts use public WordPress/API/sitemap/RSS/export surfaces only. If a
future task needs authentication, private WordPress export, database access, SSH
backend access, or destructive GitHub actions, stop for explicit owner approval
first.

## Structure

- Use `content/posts/YYYY-MM-DD-slug/index.md` page bundles.
- Keep post source snapshots in `source/`.
- Keep post assets in `assets/` and record checksums in `assets/manifest.json`.
- Preserve WordPress media basenames and downloaded bytes for media assets.
  Featured images and inline images must not be renamed or re-encoded unless a
  same-directory filename collision makes exact preservation impossible; record
  any such exception in the asset manifest.
- Keep generated machine-readable metadata in JSON and validate it against
  `schemas/`.
- Keep self-hosted third-party font source files and provenance under
  `assets/fonts/`; generated Pages copies belong under `docs/assets/fonts/`.
- Keep the GitHub Pages static site generated under `docs/`; do not hand-edit
  generated `docs/index.html`, `docs/posts/`, `docs/assets/`, or
  `docs/sheets/` outputs except through `scripts/render-site.py`.
