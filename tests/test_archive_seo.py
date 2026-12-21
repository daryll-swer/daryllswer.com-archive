import datetime as dt
import importlib.util
import json
import runpy
import shutil
import sys
import tempfile
import types
import unittest
import urllib.error
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

from lxml import html


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


def load_script(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


DRIFT = load_script("archive_seo_drift", "check-canonical-drift.py")
MONITOR = load_script("archive_seo_monitor", "external_source_monitor.py")
RENDER = load_script("archive_seo_render", "render-site.py")
MANAGE = load_script("archive_seo_manage", "manage-archive-seo.py")
VALIDATOR = load_script("archive_seo_validator", "validate-mirror.py")


class FakeResponse:
    def __init__(self, status=200, headers=None, body=b"ok"):
        self.status = status
        self.headers = headers or {}
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, limit=-1):
        return self.body[:limit]

    def getcode(self):
        return self.status


class FakeOpener:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = 0

    def open(self, request, timeout=45):
        self.calls += 1
        if self.error:
            raise self.error
        return self.response


def iso(day: int) -> str:
    return dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc) + dt.timedelta(days=day)


class ArchiveSeoTests(unittest.TestCase):
    def test_frozen_ds_promotes_seo_once_and_recovery_preserves_archive_discovery(self):
        status = DRIFT.default_status("2026-01-01T00:00:00Z")
        status["failure"]["first_failure_at"] = "2026-01-01T00:00:00Z"
        for count in range(8):
            DRIFT.record_failure(status, f"2026-02-{count + 1:02d}T00:00:00Z", "server_error", "HTTP 503")
        self.assertEqual(status["state"], "frozen_archive")
        self.assertEqual(status["seo_state"], "archive_discovery")
        self.assertIsNotNone(status["seo_activated_at"])
        DRIFT.reset_failure(status, "2026-03-01T00:00:00Z")
        self.assertEqual(status["state"], "healthy")
        self.assertEqual(status["seo_state"], "archive_discovery")

    def test_owner_verified_ds_recovery_restores_source_primary(self):
        with tempfile.TemporaryDirectory() as directory:
            status_path = Path(directory) / "archive-status.json"
            status = DRIFT.default_status("2026-01-01T00:00:00Z")
            status.update({
                "state": "frozen_archive",
                "frozen": True,
                "seo_state": "archive_discovery",
                "seo_activated_at": "2026-02-01T00:00:00Z",
            })
            status_path.write_text(json.dumps(status), encoding="utf-8")
            fake_drift = types.SimpleNamespace(
                request_posts=lambda _status, fresh: ([{"id": 1}], {}, False),
            )
            old_status_path = MANAGE.STATUS_PATH
            try:
                MANAGE.STATUS_PATH = status_path
                with mock.patch.object(MANAGE, "load_module", return_value=fake_drift):
                    MANAGE.resume_ds()
            finally:
                MANAGE.STATUS_PATH = old_status_path
            recovered = json.loads(status_path.read_text(encoding="utf-8"))
            self.assertEqual(recovered["state"], "healthy")
            self.assertEqual(recovered["seo_state"], "source_primary")
            self.assertIsNone(recovered["seo_activated_at"])

    def test_external_source_health_gates_swer_network_fallback(self):
        post = {"id": 5324}
        metadata = {"rights": {"external_fallback": True}}
        healthy = {"seo_state": "archive_discovery", "external_sources": {"5324": {"state": "healthy", "promotion_blocked": False}}}
        unavailable = {"seo_state": "archive_discovery", "external_sources": {"5324": {"state": "source_unavailable", "promotion_blocked": False}}}
        frozen = {"seo_state": "archive_discovery", "external_sources": {"5324": {"state": "frozen_source", "promotion_blocked": False}}}
        blocked = {"seo_state": "archive_discovery", "external_sources": {"5324": {"state": "degraded", "promotion_blocked": True}}}
        self.assertFalse(RENDER.post_is_seo_eligible(post, metadata, healthy))
        self.assertFalse(RENDER.post_is_seo_eligible(post, metadata, unavailable))
        self.assertTrue(RENDER.post_is_seo_eligible(post, metadata, frozen))
        self.assertFalse(RENDER.post_is_seo_eligible(post, metadata, blocked))

    def test_blocked_external_status_does_not_count_or_promote(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            status_path = root / "archive-status.json"
            registry_path = root / "rights-registry.json"
            report_path = root / "report.md"
            status_path.write_text(json.dumps(DRIFT.default_status("2026-01-01T00:00:00Z")), encoding="utf-8")
            registry_path.write_text(json.dumps({"5324": {"external_fallback": True, "original_article_url": "https://example.com/original"}}), encoding="utf-8")
            opener = FakeOpener(error=urllib.error.HTTPError("https://example.com/original", 403, "blocked", {}, None))
            with mock.patch.object(MONITOR, "REPORT_PATH", report_path):
                result = MONITOR.run(status_path=status_path, registry_path=registry_path, now=dt.datetime(2026, 1, 8, tzinfo=dt.timezone.utc), opener=opener)
            source = result["status"]["external_sources"]["5324"]
            self.assertEqual(source["state"], "degraded")
            self.assertTrue(source["promotion_blocked"])
            self.assertEqual(source["consecutive_failures"], 0)
            self.assertEqual(opener.calls, 1)

    def test_countable_external_failure_can_freeze_without_promotion_block(self):
        item = MONITOR.empty_source({"post_id": 5324, "url": "https://example.com/original"})
        for day in range(8):
            MONITOR.apply_observation(
                item,
                {"state": MONITOR.DEGRADED, "countable_failure": True, "promotion_blocked": False},
                (iso(day * 7)).isoformat().replace("+00:00", "Z"),
            )
        self.assertEqual(item["state"], MONITOR.FROZEN_SOURCE)
        self.assertFalse(item["promotion_blocked"])

    def test_targeted_external_check_keeps_other_registered_source_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            status = DRIFT.default_status("2026-01-01T00:00:00Z")
            status["external_sources"] = {
                "99": MONITOR.empty_source({"post_id": 99, "url": "https://example.com/other"})
            }
            status_path = root / "archive-status.json"
            registry_path = root / "rights-registry.json"
            report_path = root / "report.md"
            status_path.write_text(json.dumps(status), encoding="utf-8")
            registry_path.write_text(json.dumps({
                "99": {"external_fallback": True, "original_article_url": "https://example.com/other"},
                "5324": {"external_fallback": True, "original_article_url": "https://example.com/original"},
            }), encoding="utf-8")
            opener = FakeOpener(response=FakeResponse())
            with mock.patch.object(MONITOR, "REPORT_PATH", report_path):
                result = MONITOR.run(
                    status_path=status_path,
                    registry_path=registry_path,
                    force=True,
                    post_ids={5324},
                    now=dt.datetime(2026, 1, 8, tzinfo=dt.timezone.utc),
                    opener=opener,
                )
            self.assertEqual(opener.calls, 1)
            self.assertEqual(set(result["status"]["external_sources"]), {"99", "5324"})

    def test_frozen_external_source_makes_no_network_request_without_force(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            status = DRIFT.default_status("2026-01-01T00:00:00Z")
            status["external_sources"] = {
                "5324": {
                    "post_id": 5324,
                    "url": "https://example.com/original",
                    "state": "frozen_source",
                    "frozen": True,
                    "promotion_blocked": False,
                    "consecutive_failures": 8,
                    "last_checked_at": "2026-01-01T00:00:00Z",
                    "last_success_at": None,
                    "first_failure_at": "2025-12-01T00:00:00Z",
                    "last_failure_at": "2026-01-01T00:00:00Z",
                    "last_observation": None,
                }
            }
            status_path = root / "archive-status.json"
            registry_path = root / "rights-registry.json"
            report_path = root / "report.md"
            status_path.write_text(json.dumps(status), encoding="utf-8")
            registry_path.write_text(json.dumps({"5324": {"external_fallback": True, "original_article_url": "https://example.com/original"}}), encoding="utf-8")
            opener = FakeOpener(response=FakeResponse())
            with mock.patch.object(MONITOR, "REPORT_PATH", report_path):
                result = MONITOR.run(status_path=status_path, registry_path=registry_path, now=dt.datetime(2026, 1, 8, tzinfo=dt.timezone.utc), opener=opener)
            self.assertEqual(opener.calls, 0)
            self.assertEqual(result["skipped_post_ids"], ["5324"])

    def test_frozen_ds_check_makes_no_canonical_request(self):
        with tempfile.TemporaryDirectory() as directory:
            status_path = Path(directory) / "archive-status.json"
            status = DRIFT.default_status("2026-01-01T00:00:00Z")
            status.update({"state": "frozen_archive", "frozen": True, "seo_state": "archive_discovery", "seo_activated_at": "2026-01-01T00:00:00Z"})
            status_path.write_text(json.dumps(status), encoding="utf-8")
            old_path = DRIFT.STATUS_PATH
            old_argv = sys.argv
            try:
                DRIFT.STATUS_PATH = status_path
                sys.argv = ["check-canonical-drift.py"]
                with mock.patch.object(DRIFT, "request_posts", side_effect=AssertionError("network request made")):
                    self.assertEqual(DRIFT.main(), 0)
            finally:
                DRIFT.STATUS_PATH = old_path
                sys.argv = old_argv

    def test_normal_sitemap_is_parseable_and_robots_copy_is_cleaned_not_generated(self):
        self.assertFalse(hasattr(RENDER, "render_robots"))
        with tempfile.TemporaryDirectory() as directory:
            old_out = RENDER.OUT
            try:
                RENDER.OUT = Path(directory) / "docs"
                RENDER.OUT.mkdir()
                (RENDER.OUT / "robots.txt").write_text("stale", encoding="utf-8")
                (RENDER.OUT / "feed.xml").write_text("stale", encoding="utf-8")
                RENDER.clean_generated_site()
                self.assertFalse((RENDER.OUT / "robots.txt").exists())
                RENDER.render_sitemap([], {}, {"seo_state": "source_primary"})
                locations = ET.parse(RENDER.OUT / "sitemap.xml").findall(".//{*}loc")
                self.assertEqual([loc.text for loc in locations], [RENDER.PAGES_BASE_URL])
                self.assertFalse((RENDER.OUT / "feed.xml").exists())
                self.assertFalse((RENDER.OUT / "robots.txt").exists())
            finally:
                RENDER.OUT = old_out

    def test_rendered_seo_across_source_freeze_states(self):
        base = "https://daryll-swer.github.io/daryllswer.com-archive/"
        sheet = "sheets/as141253-ipv6-architecture-example/"
        posts = json.loads((ROOT / "archive-manifest.json").read_bytes())["posts"]
        registry = json.loads((ROOT / "content/rights-registry.json").read_bytes())
        external = {int(post_id): rights for post_id, rights in registry.items() if rights.get("external_fallback")}
        self.assertTrue(external.keys() <= {post["id"] for post in posts})

        snapshots = {
            sheet + path.relative_to(ROOT / "data" / sheet).as_posix()
            for path in (ROOT / "data" / sheet / "html").rglob("*.html")
        }
        self.assertTrue(snapshots)
        posts_by_route = {f"posts/{post['slug']}/": post for post in posts}
        post_routes = {post["id"]: route for route, post in posts_by_route.items()}
        visual = sheet + "visual.html"
        pages = {route: route + "index.html" for route in ["", sheet, *posts_by_route]}
        pages.update({route: route for route in [visual, *sorted(snapshots)]})
        normal_heads = {}

        def assert_repost_provenance(document, rights):
            original = rights["original_article_url"]
            notices = document.xpath(".//blockquote[.//a[@href=$original]]", original=original)
            self.assertEqual(len(notices), 1)
            self.assertIn(rights["publisher"], notices[0].xpath("string(.//a[@href=$original])", original=original))
            self.assertIn(f"{rights['rights_holder']}. All rights reserved.", notices[0].text_content())

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("assets", "content", "data"):
                shutil.copytree(ROOT / name, root / name)
            shutil.copyfile(ROOT / "archive-manifest.json", root / "archive-manifest.json")
            # The renderer derives its output and mutable sheet paths from its own location.
            renderer = root / "scripts/render-site.py"
            renderer.parent.mkdir()
            shutil.copyfile(SCRIPTS / renderer.name, renderer)
            output = root / "docs"

            for state, ds_frozen, sn_frozen in (
                ("source_primary", False, False),
                ("ds_frozen_only", True, False),
                ("both_frozen", True, True),
            ):
                with self.subTest(state=state):
                    status = {
                        "state": "frozen_archive" if ds_frozen else "healthy",
                        "frozen": ds_frozen,
                        "seo_state": "archive_discovery" if ds_frozen else "source_primary",
                        "seo_activated_at": "2026-12-01T00:00:00Z" if ds_frozen else None,
                        "external_sources": {
                            str(post_id): {
                                "state": "frozen_source" if sn_frozen else "healthy",
                                "frozen": sn_frozen,
                                "promotion_blocked": False,
                            }
                            for post_id in external
                        },
                    }
                    (root / "archive-status.json").write_text(json.dumps(status), encoding="utf-8")
                    no_network = AssertionError("renderer attempted a network request")
                    with (
                        mock.patch("socket.getaddrinfo", side_effect=no_network),
                        mock.patch("socket.socket.connect", side_effect=no_network),
                    ):
                        self.assertEqual(runpy.run_path(str(renderer))["main"](), 0)

                    eligible_posts = [post for post in posts if ds_frozen and (sn_frozen or post["id"] not in external)]
                    eligible_routes = {""}
                    if ds_frozen:
                        eligible_routes.update({sheet, visual})
                        eligible_routes.update(post_routes[post["id"]] for post in eligible_posts)

                    html_xml_files = {
                        path.relative_to(output).as_posix()
                        for path in output.rglob("*") if path.suffix in {".html", ".xml"} and path.is_file()
                    }
                    expected_files = set(pages.values()) | {"sitemap.xml"}
                    if ds_frozen:
                        expected_files.add("feed.xml")
                    self.assertEqual(html_xml_files, expected_files)

                    for route, path in pages.items():
                        with self.subTest(route=route or "/"):
                            document = html.parse(str(output / path), html.HTMLParser(encoding="utf-8"))
                            head = document.find("head")
                            metadata = {
                                "title": head.xpath("title/text()"),
                                "description": head.xpath("meta[@name='description']/@content"),
                                "canonical": head.xpath("link[@rel='canonical']/@href"),
                                "open_graph": [
                                    (tag.get("property"), tag.get("content"))
                                    for tag in head.xpath("meta[starts-with(@property, 'og:')]")
                                ],
                            }
                            if not ds_frozen:
                                normal_heads[route] = metadata
                            else:
                                self.assertEqual(metadata, normal_heads[route])
                            self.assertEqual(metadata["canonical"], [base + route])
                            self.assertEqual(head.xpath("meta[@property='og:url']/@content"), [base + route])
                            verification = head.xpath("meta[@name='google-site-verification']/@content")
                            self.assertEqual(verification, [] if route else ["xEHOYZuv2ksSHn7MsBoCv9bkRPlwSFgyGoMtcn6lQIY"])
                            if route in snapshots:
                                self.assertNotIn('http-equiv="refresh"', (output / path).read_text(encoding="utf-8").lower())
                                csp = head.xpath("meta[@http-equiv='Content-Security-Policy']/@content")
                                self.assertEqual(len(csp), 1)
                                self.assertIn("script-src 'none'", csp[0])
                            robots = [] if route in eligible_routes else ["noindex,nofollow" if route in snapshots else "noindex,follow"]
                            self.assertEqual(head.xpath("meta[@name='robots']/@content"), robots)
                            self.assertEqual(
                                head.xpath("link[@rel='alternate' and @type='application/rss+xml']/@href"),
                                ["feed.xml"] if ds_frozen and not route else [],
                            )
                            post = posts_by_route.get(route)
                            if post and post["id"] in external:
                                assert_repost_provenance(document.getroot(), external[post["id"]])

                    sitemap = ET.parse(output / "sitemap.xml")
                    namespace = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
                    self.assertCountEqual(
                        [url.findtext("sm:loc", namespaces=namespace) for url in sitemap.findall("sm:url", namespace)],
                        [base + route for route in eligible_routes],
                    )
                    if ds_frozen:
                        items = ET.parse(output / "feed.xml").findall("channel/item")
                        recent = sorted(eligible_posts, key=lambda post: (post["published"], post["id"]), reverse=True)[:10]
                        self.assertEqual(
                            [(item.findtext("guid"), item.findtext("link")) for item in items],
                            [(f"urn:daryllswer-com-archive:wordpress-post:{post['id']}", base + post_routes[post["id"]]) for post in recent],
                        )
                        for item, post in zip(items, recent, strict=True):
                            self.assertEqual(item.find("guid").get("isPermaLink"), "false")
                            if post["id"] in external:
                                body = item.findtext("{http://purl.org/rss/1.0/modules/content/}encoded")
                                assert_repost_provenance(html.fragment_fromstring(body, create_parent="div"), external[post["id"]])

    def test_canonical_drift_report_uses_only_the_supported_recovery_path(self):
        report = DRIFT.render_report(DRIFT.default_status("2026-01-01T00:00:00Z"), None, "test")
        self.assertIn("scripts/manage-archive-seo.py resume-ds --owner-verified", report)
        self.assertNotIn("Edit `archive-status.json`", report)

    def test_archive_feed_uses_local_absolute_urls_and_stable_id_guid(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bundle = root / "content" / "posts" / "2026-01-01-example"
            (bundle / "source").mkdir(parents=True)
            (bundle / "source" / "rendered-article.html").write_text('<p onclick="x">Body <a href="../other/">local</a><a href="javascript:alert(1)">unsafe</a><img src="assets/image.png" onerror="x"></p><script>top.location="https://evil.test"</script>', encoding="utf-8")
            (bundle / "index.md").write_text("# Example\n\nExcerpt text.", encoding="utf-8")
            metadata = {"categories": [{"name": "Networking"}], "excerpt": "Excerpt text.", "author": {"name": "Guest & Co"}}
            (bundle / "metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
            post = {"id": 77, "slug": "example", "title": "Example", "canonical_url": "https://www.daryllswer.com/example/", "published": "2026-01-01T00:00:00+00:00", "modified": "2026-01-02T00:00:00+00:00", "bundle_path": "content/posts/2026-01-01-example"}
            old_root, old_out = RENDER.ROOT, RENDER.OUT
            try:
                RENDER.ROOT = root
                RENDER.OUT = root / "docs"
                status = {"seo_state": "archive_discovery", "external_sources": {}}
                RENDER.render_sitemap([post], {"example": metadata}, status)
                RENDER.render_feed([post], {"example": metadata}, {}, status)
                feed = ET.fromstring((root / "docs" / "feed.xml").read_bytes())
                item = feed.find("channel/item")
                self.assertIsNotNone(item)
                self.assertEqual(item.findtext("guid"), "urn:daryllswer-com-archive:wordpress-post:77")
                self.assertEqual(item.find("guid").get("isPermaLink"), "false")
                self.assertEqual(item.findtext("{http://purl.org/dc/elements/1.1/}creator"), "Guest & Co")
                body = item.find("{http://purl.org/rss/1.0/modules/content/}encoded").text or ""
                self.assertNotIn('href="../', body)
                self.assertNotIn("javascript:", body)
                self.assertNotIn("onerror", body)
                self.assertNotIn("onclick", body)
                self.assertNotIn("<script", body)
                self.assertIn("Body", body)
                self.assertIn("https://daryll-swer.github.io/daryllswer.com-archive/posts/", body)
                self.assertIn("https://daryll-swer.github.io/daryllswer.com-archive/", item.findtext("link"))
            finally:
                RENDER.ROOT, RENDER.OUT = old_root, old_out

    def test_feed_distinguishes_editorial_text_from_wordpress_boilerplate(self):
        self.assertFalse(VALIDATOR.has_feed_chrome("<p>The route appeared first on the core router.</p>"))
        self.assertFalse(VALIDATOR.has_feed_chrome("<p>The post about BGP appeared first on our engineering blog.</p>"))
        self.assertTrue(VALIDATOR.has_feed_chrome(
            '<p>The post <a href="https://example.org/post/">Title</a> appeared first on '
            '<a href="https://example.org/">Example</a>.</p>'
        ))
        self.assertTrue(VALIDATOR.has_feed_chrome("<comments>url</comments>"))

    def test_archive_discovery_excludes_healthy_external_repost_from_sitemap_and_feed(self):
        # Exercise the policy even after the repost ages out of RSS or is retired.
        rights = json.loads((ROOT / "tests/fixtures/repost-rights.json").read_bytes())["5324"]
        post = {
            "id": 5324, "title": "Repost", "slug": "repost", "bundle_path": "content/posts/2026-06-04-repost",
            "canonical_url": "https://www.daryllswer.com/repost/", "published": "2026-06-04T12:00:00",
        }
        posts = [post]
        metadata = {"repost": {"rights": rights, "excerpt": "Repost"}}
        route = RENDER.PAGES_BASE_URL + "posts/repost/"
        status = {
            "seo_state": "archive_discovery",
            "seo_activated_at": "2026-08-01T00:00:00Z",
            "external_sources": {"5324": {"state": "healthy", "promotion_blocked": False}},
        }
        with tempfile.TemporaryDirectory() as directory, mock.patch.object(RENDER, "ROOT", Path(directory)):
            source = RENDER.ROOT / post["bundle_path"] / "source"
            source.mkdir(parents=True)
            (source / "rendered-article.html").write_text("<p>Repost text</p>", encoding="utf-8")
            canonical_map = RENDER.canonical_post_route_map(posts)
            old_out = RENDER.OUT
            try:
                RENDER.OUT = Path(directory) / "docs"
                RENDER.render_sitemap(posts, metadata, status)
                RENDER.render_feed(posts, metadata, canonical_map, status)
                sitemap = ET.fromstring((RENDER.OUT / "sitemap.xml").read_bytes())
                locations = [item.findtext("{http://www.sitemaps.org/schemas/sitemap/0.9}loc") for item in sitemap]
                self.assertNotIn(route, locations)
                self.assertIn("https://daryll-swer.github.io/daryllswer.com-archive/sheets/as141253-ipv6-architecture-example/", locations)
                feed = ET.fromstring((RENDER.OUT / "feed.xml").read_bytes())
                ids = {item.findtext("guid") for item in feed.findall("channel/item")}
                self.assertNotIn("urn:daryllswer-com-archive:wordpress-post:5324", ids)
                self.assertTrue(feed.findtext("channel/lastBuildDate"))
                self.assertEqual(
                    feed.findtext("channel/image/url"),
                    "https://daryll-swer.github.io/daryllswer.com-archive/assets/brand/01_DS_Favicon_Dark_Mode-512.png",
                )
                status["external_sources"]["5324"]["state"] = "frozen_source"
                RENDER.render_sitemap(posts, metadata, status)
                self.assertIn(route, [loc.text for loc in ET.parse(RENDER.OUT / "sitemap.xml").findall(".//{*}loc")])
                RENDER.render_feed(posts, metadata, canonical_map, status)
                feed = ET.fromstring((RENDER.OUT / "feed.xml").read_bytes())
                bgp = next(
                    item for item in feed.findall("channel/item")
                    if item.findtext("guid") == "urn:daryllswer-com-archive:wordpress-post:5324"
                )
                self.assertIsNone(bgp.find("{http://purl.org/dc/elements/1.1/}creator"))
                body = bgp.find("{http://purl.org/rss/1.0/modules/content/}encoded").text or ""
                self.assertIn(rights["original_article_url"], body)
                self.assertIn("Swer Networks", body)
            finally:
                RENDER.OUT = old_out


if __name__ == "__main__":
    unittest.main()
