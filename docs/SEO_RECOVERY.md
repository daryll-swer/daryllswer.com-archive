# Archive SEO Recovery

## Purpose

`archive_discovery` and `frozen_source` are deliberate, non-automatic fallback
states. A later successful HTTP response is not enough to restore source
priority: the response could be a temporary recovery, an unrelated redirect,
or a source no longer controlled by the expected owner.

Do not edit `archive-status.json` manually. Use the commands below only after
the owner has verified current control of the relevant public source and the
expected article/service is present.

## Approved Fallback Preview

The archive already uses its own GitHub Pages URLs for HTML canonical links
and Open Graph URLs. Fallback changes indexing eligibility, not page identity:
titles, descriptions, canonical links and Open Graph fields stay the same.
For example, the [Edge Router & BNG guide](https://daryll-swer.github.io/daryllswer.com-archive/posts/edge-router-bng-optimisation-guide-for-isps/)
keeps its archive URL, title, excerpt and archive-hosted preview image. Its
visible link to the original remains as provenance. Fallback just removes
`<meta name="robots" content="noindex,follow">` from the article's metadata.

**Eligible** means no robots meta restriction and a place in the archive
sitemap. It does not guarantee indexing. The table records the approved
inventory at `c418c81`; later content changes may alter counts, not the rules.

| Archive page | Source priority | DS frozen; Swer Networks not frozen | Both frozen |
|---|---|---|---|
| Archive homepage | Eligible | Eligible; adds RSS link | Same |
| An Interesting Folk Tale Behind the Khasi Matrilineal System | `noindex,follow` | Eligible | Eligible |
| Behavioural Differences of IPv6 Subnet-Router Anycast | `noindex,follow` | Eligible | Eligible |
| BGP Router ID Structuring in IPv6 Native Networks | `noindex,follow` | `noindex,follow` | Eligible |
| BGPlay Data Misinterpretation | `noindex,follow` | Eligible | Eligible |
| Drop Early, Drop Often | `noindex,follow` | Eligible | Eligible |
| Edge Router & BNG Optimisation Guide for ISPs | `noindex,follow` | Eligible | Eligible |
| How Did I Set Up My Own Autonomous System? | `noindex,follow` | Eligible | Eligible |
| How to Bring Data Centre-Like Connectivity to Your Home With IPTTTH | `noindex,follow` | Eligible | Eligible |
| How to Configure Routed IPv6 in Docker | `noindex,follow` | Eligible | Eligible |
| Interesting IPv6 Observation on NDP | `noindex,follow` | Eligible | Eligible |
| IPv6 Architecture and Subnetting Guide | `noindex,follow` | Eligible | Eligible |
| IPv6 Router Advertisement | `noindex,follow` | Eligible | Eligible |
| Let's Talk About CGNAT and IPv6, Yet Again | `noindex,follow` | Eligible | Eligible |
| Multi-WAN Setups With Retail ISPs, Part 1 | `noindex,follow` | Eligible | Eligible |
| Multi-WAN Setups With Retail ISPs, Part 2 | `noindex,follow` | Eligible | Eligible |
| Navigating a BGP Zombie Outbreak on Juniper Routers | `noindex,follow` | Eligible | Eligible |
| Out-of-Band Network Design for Service Provider Networks | `noindex,follow` | Eligible | Eligible |
| Shortcomings of CGNAT and Potential Workarounds | `noindex,follow` | Eligible | Eligible |
| The Human Side of ISPs | `noindex,follow` | Eligible | Eligible |
| AS141253 IPv6 workbook | `noindex,follow` | Eligible | Eligible |
| AS141253 IPv6 visual model | `noindex,follow` | Eligible | Eligible |
| All 10 raw workbook HTML snapshots | `noindex,nofollow` | Unchanged; excluded | Unchanged; excluded |
| Sitemap | 1 URL | 21 URLs | 22 URLs |
| RSS feed | Not published | 10 most recent eligible articles | 10 most recent eligible articles, including the BGP repost for this inventory |

The weekly workflow activates archive discovery after eight consecutive
qualifying DS failures spanning at least 30 days. The registered Swer Networks
original must independently meet the same threshold before the BGP repost
becomes eligible. This is an outage threshold, not evidence about the owner.
Blocked requests and invalid responses do not qualify. The archive sitemap
and feed are generated from archived data; they do not need the source sitemap
or feed. The automated transition does not require a maintainer sign-off.
The reverse transition does, as documented below.

## Before Recovery

Use the reviewed hash-locked Python environment from
[the fresh-checkout guide](HANDOFF.md#reproducible-python-setup), retaining its
`PYTHON` variable for the commands below. Do not assume a repository-local
`.venv` exists. `make validate` checks local
integrity only; run `make validate-live` separately after recovery to compare
the restored source. A successful source observation is not proof of domain
ownership and is not proof that a Pages deployment succeeded.

## DS Recovery

Use this procedure when `archive-status.json` is `frozen_archive` and the DS
site is again demonstrably owner-controlled.

1. Confirm the current public DS REST collection is available and the service,
   domain, and content are under the expected owner control.
2. Use the installed project Python environment to make a fresh public REST
   observation and explicitly restore `source_primary`:

```sh
: "${PYTHON:?Set PYTHON to the reviewed environment interpreter}"
"$PYTHON" scripts/manage-archive-seo.py resume-ds --owner-verified
make PYTHON="$PYTHON" render-site
"$PYTHON" -m py_compile scripts/*.py
git diff --check
make PYTHON="$PYTHON" validate
make PYTHON="$PYTHON" validate-live
make PYTHON="$PYTHON" scan-secrets
git status --short
```

3. Review the diff. A correct DS recovery removes `docs/feed.xml`, removes the
   homepage RSS alternate link, returns archive reader routes to
   `noindex,follow`, and reduces the sitemap to the archive homepage.
4. Commit and push only after that review. The command does not reconcile or
   overwrite article content; run the normal drift/reconciliation workflow
   separately if source content also changed. Verify that the successful
   Pages deployment revision equals the approved main revision.

## External-Original Recovery

Use this procedure when a registry-marked source has reached `frozen_source`
and is now again owner-controlled. The affected post becomes `noindex` again;
it remains visible in the archive index.

1. Confirm the exact original source URL, rights holder, and article are under
   expected owner control.
2. For the BGP Router ID repost, force exactly one bounded check of WordPress
   post ID `5324` and restore its source health:

```sh
: "${PYTHON:?Set PYTHON to the reviewed environment interpreter}"
"$PYTHON" scripts/manage-archive-seo.py resume-external --post-id 5324 --owner-verified
make PYTHON="$PYTHON" render-site
"$PYTHON" -m py_compile scripts/*.py
git diff --check
make PYTHON="$PYTHON" validate
make PYTHON="$PYTHON" scan-secrets
git status --short
```

3. Review the sitemap and feed diff. The affected post must be absent from
both, even if DS remains in `archive_discovery`.
4. Commit and push only after the review.

For a future registry-marked post, substitute its immutable WordPress ID. The
recovery command refuses IDs not explicitly opted into external fallback.

## Guardrails

- `--owner-verified` is an explicit maintainer acknowledgement, not a
  technical proof of ownership.
- `scripts/manage-archive-seo.py` performs the fresh public request itself.
  It refuses recovery when that request does not return a current healthy
  observation.
- Scheduled monitoring never performs this transition. It makes one low-volume
  weekly public request only while the source is active, and makes none for a
  frozen source unless a maintainer invokes this recovery path.
- No recovery command rewrites Git history, changes repository visibility, or
  mutates mirrored article content.
- A blocked or failed forced probe must not clear the frozen no-request
  sentinel. Access restrictions and invalid responses are not evidence of
  recovery or qualifying outage observations.
- If publication fails after an approved recovery commit, retry the explicit
  Pages workflow for the current revision. Do not repeat state transitions or
  create an empty commit to force a deployment.
