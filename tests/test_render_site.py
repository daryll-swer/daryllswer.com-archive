import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import warnings
from pathlib import Path
from unittest.mock import patch

from PIL import Image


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


RENDER = load_script("render_site_open_graph", "render-site.py")
VALIDATOR = load_script("validate_site_open_graph", "validate-mirror.py")
SYNC = load_script("sync_site_test", "sync-wordpress-posts.py")


class ImageDimensionTests(unittest.TestCase):
    def test_download_preserves_bytes_when_optional_probe_raises_a_warning(self):
        with tempfile.TemporaryDirectory() as directory, Image.new("RGB", (3, 2)) as image:
            root = Path(directory)
            fixture = root / "source.png"
            image.save(fixture)
            body = fixture.read_bytes()
            with (
                patch.object(SYNC, "request", return_value=(body, {"Content-Type": "image/png"})),
                patch.object(SYNC, "relpath", side_effect=lambda path: path.relative_to(root).as_posix()),
                patch.object(Image, "MAX_IMAGE_PIXELS", 4),
                warnings.catch_warnings(),
            ):
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                asset = SYNC.download_asset("https://example.com/image.png", root / "assets", "inline")
            self.assertEqual((asset["width"], asset["height"]), (None, None))
            self.assertEqual(asset["sha256"], hashlib.sha256(body).hexdigest())
            self.assertEqual((root / asset["local_path"]).read_bytes(), body)

    def test_validator_restricts_all_favicon_reads_to_png(self):
        paths = {
            ROOT / VALIDATOR.PAGES_FAVICON_SOURCE_PATH,
            ROOT / VALIDATOR.PAGES_FAVICON_DERIVATIVE_PATH,
            ROOT / VALIDATOR.PAGES_FAVICON_OUTPUT_PATH,
        }
        errors = []
        with patch.object(Image, "open", wraps=Image.open) as opened:
            VALIDATOR.validate_brand_assets(errors)
        self.assertEqual(errors, [])
        self.assertEqual({call.args[0] for call in opened.call_args_list}, paths)
        for call in opened.call_args_list:
            self.assertEqual(call.kwargs.get("formats"), ("PNG",))

    def test_dimension_probe_uses_only_audited_decoders_and_preserves_bytes(self):
        with tempfile.TemporaryDirectory() as directory, Image.new("RGB", (3, 2)) as image:
            # Use the same misleading suffix for every format. Only the bytes count.
            path = Path(directory) / "media.png"
            for fmt in ("PNG", "JPEG", "WEBP", "GIF", "AVIF", "TIFF"):
                with self.subTest(format=fmt):
                    image.save(path, format=fmt)
                    original = path.read_bytes()
                    expected = (None, None) if fmt == "TIFF" else (3, 2)
                    self.assertEqual(SYNC.image_dimensions(path), expected)
                    self.assertEqual(path.read_bytes(), original)


class RenderSiteOfflineTests(unittest.TestCase):
    def test_current_archive_renders_and_passes_offline_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in (".github", "assets", "content", "data", "LICENSES", "schemas", "scripts"):
                shutil.copytree(ROOT / name, root / name, ignore=shutil.ignore_patterns("__pycache__"))
            for name in (
                "archive-manifest.json", "archive-status.json", "LICENSING.md", "README.md",
                "docs/CANONICAL_DRIFT.md", "docs/EXTERNAL_SOURCE_STATUS.md", "docs/SEO_RECOVERY.md",
            ):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, target)

            rendered = subprocess.run(
                [sys.executable, "scripts/render-site.py"], cwd=root, capture_output=True, text=True, timeout=60,
            )
            self.assertEqual(rendered.returncode, 0, rendered.stdout + rendered.stderr)
            validated = subprocess.run(
                [sys.executable, "scripts/validate-mirror.py", "--offline", "--no-report"],
                cwd=root, capture_output=True, text=True, timeout=60,
            )
            self.assertEqual(validated.returncode, 0, validated.stdout + validated.stderr)

            # A truncated capture must not redefine which links should exist.
            post = json.loads((root / "archive-manifest.json").read_bytes())["posts"][0]
            bundle = root / post["bundle_path"]
            page = root / "docs" / "posts" / post["slug"] / "index.html"
            upload = "https://www.daryllswer.com/wp-content/uploads/diagram.png"
            original = page.read_text(encoding="utf-8")
            page.write_text(original.replace("</article>", f"<code>{upload}</code></article>"), encoding="utf-8")
            mentioned = subprocess.run(validated.args, cwd=root, capture_output=True, text=True, timeout=60)
            self.assertEqual(mentioned.returncode, 0, mentioned.stderr)
            page.write_text(original.replace("</article>", f'<img src="{upload}"></article>'), encoding="utf-8")
            home = root / "docs" / "index.html"
            route = f'posts/{post["slug"]}/'
            home.write_text(home.read_text(encoding="utf-8").replace(f'href="{route}"', 'href="posts/wrong/"'), encoding="utf-8")
            (bundle / "source" / "rendered-article.html").write_text("<p>Truncated.</p>", encoding="utf-8")
            broken = subprocess.run(validated.args, cwd=root, capture_output=True, text=True, timeout=60)
            self.assertNotEqual(broken.returncode, 0)
            self.assertIn("source/rendered-article.html checksum mismatch", broken.stderr)
            self.assertIn("still links WordPress upload media", broken.stderr)
            self.assertIn("index post links", broken.stderr)


class ArticleReferenceTests(unittest.TestCase):
    post = {
        "id": 77,
        "slug": "example-article",
        "canonical_url": "https://www.daryllswer.com/example-article/",
        "bundle_path": "content/posts/2026-01-01-example-article",
    }
    sheet_url = "https://docs.google.com/spreadsheets/d/e/2PACX-1vQ32t5C9BW-rV36gUo93uYcLw9GMPqg7BMks8u17dlLhWmIUzIdCe4iexLBQKdnDwykAom929K2dTxR/pubhtml"
    markdown_visual = "../../../data/sheets/as141253-ipv6-architecture-example/visual.html"
    pages_visual = "../../sheets/as141253-ipv6-architecture-example/visual.html"

    def render_article(self, source):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / self.post["bundle_path"] / "source" / "rendered-article.html"
            path.parent.mkdir(parents=True)
            path.write_text(source, encoding="utf-8")
            with patch.object(RENDER, "ROOT", root):
                return RENDER.article_body_html(self.post, {})

    def test_plain_media_links_follow_source_without_inventing_a_player(self):
        original = "https://media.example.test/episode"
        changed = "https://media.example.test/new-episode"
        cases = {"linked": [original], "changed": [changed], "repeated": [changed, changed], "removed": []}
        for name, urls in cases.items():
            with self.subTest(name=name):
                source = "<p>Article text.</p>" + "".join(f'<p><a href="{url}">Listen</a></p>' for url in urls)
                article = RENDER.lxml.html.fragment_fromstring(self.render_article(source), create_parent="div")
                self.assertEqual(article.xpath('.//a[starts-with(@href, "https://media.example.test/")]/@href'), urls)
                self.assertFalse(article.xpath(".//iframe|.//audio|.//video|.//embed|.//object"))
                self.assertFalse(article.xpath('.//*[contains(concat(" ", normalize-space(@class), " "), " media-embed ")]'))

    def test_source_player_keeps_only_safe_fallback(self):
        url = "https://media.example.test/player?id=42"
        article = RENDER.lxml.html.fragment_fromstring(
            self.render_article(f'<iframe src="{url}" title="Episode"></iframe>'), create_parent="div",
        )
        self.assertFalse(article.xpath(".//iframe"))
        self.assertEqual(article.xpath('.//div[@class="media-embed"]//a[@class="media-fallback"]/@href'), [url])

    def assert_sheet_links(self, source, output, *, markdown, expected_error=None):
        source_doc = RENDER.lxml.html.fragment_fromstring(source, create_parent="div")
        if markdown:
            hrefs = output
        else:
            page_doc = RENDER.lxml.html.fragment_fromstring(output, create_parent="div")
            hrefs = VALIDATOR.article_anchor_hrefs(page_doc)
        errors = []
        VALIDATOR.validate_article_destinations(self.post, source_doc, hrefs, errors, markdown=markdown)
        if expected_error:
            self.assertEqual(len(errors), 1, errors)
            self.assertIn(expected_error, errors[0])
        else:
            self.assertEqual(errors, [])

    def test_sheet_mapping_tracks_eligible_source_links_in_both_formats(self):
        link = f'<a href="{self.sheet_url}">Workbook</a>'
        other = self.sheet_url.replace("/pubhtml", "/other")
        replaced = f'<a href="{other}">Different workbook</a>'
        mentions = f'<p>{self.sheet_url}</p><pre><code>&lt;a href="{self.sheet_url}"&gt;</code></pre>'
        cta = f'<p>You can claim your free 30-day trial using this {link}</p>'
        cases = {
            "linked": (link, 1, 1),
            "replaced": (replaced, 0, 0),
            "repeated": (link + f'<a href="{self.sheet_url[6:]}/">Workbook again</a>' + replaced, 2, 2),
            "removed": ("<p>No workbook reference.</p>", 0, 0),
            "ineligible": (mentions + cta, 0, 0),
            "heading": (f'<h2>{link}</h2>', 0, 1),
            "active link in code": (f'<pre><code>{link}</code></pre>', 0, 1),
            "frame fallback": (f'<iframe src="{self.sheet_url}"></iframe>', 1, 1),
        }
        for name, (raw, markdown_count, pages_count) in cases.items():
            with self.subTest(name=name):
                source, _ = SYNC.sanitise_operational_ctas(raw, full_document=False)
                markdown = SYNC.MarkdownConverter({}, None).convert_fragment(source, self.post["canonical_url"])
                html = self.render_article(source)
                self.assertEqual(VALIDATOR.article_markdown_hrefs(markdown).count(self.markdown_visual), markdown_count)
                body = RENDER.lxml.html.fragment_fromstring(html, create_parent="div")
                self.assertEqual(VALIDATOR.article_anchor_hrefs(body).count(self.pages_visual), pages_count)
                if replaced in raw:
                    self.assertIn(other, VALIDATOR.article_markdown_hrefs(markdown))
                    self.assertIn(other, body.xpath('.//a/@href'))
                self.assert_sheet_links(source, markdown, markdown=True)
                self.assert_sheet_links(source, html, markdown=False)

    def test_validator_rejects_missing_wrong_and_stale_sheet_links_in_both_formats(self):
        source = f'<a href="{self.sheet_url}">Workbook</a><a href="{self.sheet_url}">Again</a>'
        for markdown, target in ((True, self.markdown_visual), (False, self.pages_visual)):
            def link(href):
                return f'[Workbook]({href})' if markdown else f'<a href="{href}">Workbook</a>'

            local = link(target)
            code = f'`{local}`\n\n```\n{local}\n```\n' if markdown else f'<pre><code>{target}</code></pre>'
            for output, actual in ((code, 0), (local, 1), (link(self.sheet_url) + "\n" + link(target.replace("visual", "index")), 0)):
                with self.subTest(markdown=markdown, output=output):
                    self.assert_sheet_links(source, output, markdown=markdown, expected_error=f"has {actual} archived AS141253 visual links; expected 2")
            with self.subTest(markdown=markdown, stale=True):
                self.assert_sheet_links("<p>Removed.</p>", local, markdown=markdown, expected_error="expected 0")
                self.assert_sheet_links(source, local + local + link(self.sheet_url), markdown=markdown, expected_error="remote workbook")

    def test_outbound_destinations_and_fallbacks_follow_each_capture(self):
        url = "https://example.test/episode_(new)"
        link = f'<p><a href="{url}">Episode</a></p>'
        frame = f'<iframe src="{url}"></iframe>'
        for source in (link, frame, link * 2, ""):
            for markdown in (True, False):
                with self.subTest(source=source, markdown=markdown):
                    if markdown:
                        output = SYNC.MarkdownConverter({}, None).convert_fragment(source, self.post["canonical_url"])
                    else:
                        output = self.render_article(source)
                    self.assert_sheet_links(source, output, markdown=markdown)
                    if source:
                        for broken in ("", output.replace(url, "https://example.test/old")):
                            self.assert_sheet_links(source, broken, markdown=markdown, expected_error="outbound links differ")
                        self.assert_sheet_links("", output, markdown=markdown, expected_error="outbound links differ")

    def test_markdown_does_not_truncate_unbalanced_url_parentheses(self):
        for url in ("https://example.test/player?tag=a)b", "https://example.test/(part"):
            for source in (f'<iframe src="{url}"></iframe>', f'<a href="{url}">Episode</a>'):
                with self.subTest(source=source):
                    markdown = SYNC.MarkdownConverter({}, None).convert_fragment(source, self.post["canonical_url"])
                    self.assertIn(f"](<{url}>)", markdown)
                    self.assert_sheet_links(source, markdown, markdown=True)
                    broken = markdown.replace(f"<{url}>", url)
                    self.assert_sheet_links(source, broken, markdown=True, expected_error="outbound links differ")

    def test_literal_entity_in_destination_survives_markdown_decoding(self):
        for suffix in ("rock&copy;", "a)b&#169;", "a&#xA9;"):
            url = "https://example.test/episode?tag=" + suffix
            escaped = url.replace("&", "&amp;")
            for source in (f'<a href="{escaped}">Listen</a>', f'<iframe src="{escaped}"></iframe>'):
                with self.subTest(source=source):
                    markdown = SYNC.MarkdownConverter({}, None).convert_fragment(source, self.post["canonical_url"])
                    self.assertIn(escaped, markdown)
                    self.assertEqual(VALIDATOR.article_markdown_hrefs(markdown), [url])
                    self.assert_sheet_links(source, markdown.replace(escaped, url), markdown=True, expected_error="outbound links differ")
                    if suffix == "rock&copy;":
                        malformed = markdown.replace("&amp;copy;", "&ampcopy;")
                        self.assert_sheet_links(source, malformed, markdown=True, expected_error="outbound links differ")

    def test_inconsistent_capture_cannot_replace_existing_assets(self):
        post = {"id": 77, "slug": "example", "date": "2026-01-01", "link": self.post["canonical_url"]}
        with tempfile.TemporaryDirectory() as directory, patch.object(SYNC, "ROOT", Path(directory)):
            asset = Path(directory) / "content/posts/2026-01-01-example/assets/diagram.png"
            asset.parent.mkdir(parents=True)
            asset.write_bytes(b"preserve")
            with patch.object(SYNC, "request", return_value=(b"<html></html>", {})):
                with self.assertRaisesRegex(ValueError, "empty or missing"):
                    SYNC.sync_post({**post, "content": {"rendered": " "}}, "2026-01-01", rights_registry={})
            self.assertEqual(asset.read_bytes(), b"preserve")
            header = f'<link rel="canonical" href="{post["link"]}">'
            fragment = "<p>Opening</p><p>Conclusion</p>"
            valid_page = header + f"<article>{fragment}</article>"
            SYNC.verify_article_capture(self.post, fragment, valid_page)
            image = '<img src="/wp-content/uploads/diagram.png">'
            illustrated = header + f"<article>{fragment}{image}</article>"
            SYNC.verify_article_capture(self.post, fragment + image, illustrated)
            for rest, page in (
                (fragment, "<html>Maintenance</html>"),
                (fragment, header + "<article>Temporarily unavailable</article>"),
                ("<p>Opening</p>", valid_page),
                (fragment, header + "<article><p>Opening</p></article>"),
                (fragment, valid_page.replace("example-article", "other-article")),
                (fragment, illustrated),
                (fragment + image, valid_page),
            ):
                with self.subTest(rest=rest, page=page), patch.object(SYNC, "request", return_value=(page.encode(), {})):
                    with self.assertRaises(ValueError):
                        SYNC.sync_post({**post, "content": {"rendered": rest}}, "2026-01-01", rights_registry={})
                    self.assertEqual(asset.read_bytes(), b"preserve")


class RenderSiteOpenGraphTests(unittest.TestCase):
    def test_reader_shell_has_skip_link_and_sitemap_navigation(self):
        page = RENDER.page_shell("Article", "Description", RENDER.site_header("../") + '<main id="main-content">Body</main>', "theme.css", "posts/example/")
        self.assertIn('href="#main-content">Skip to content</a>', page)
        self.assertIn('href="../sitemap.xml">Sitemap</a>', page)
        self.assertIn('name="robots" content="noindex,follow"', page)

    def test_article_body_sanitizes_source_before_adding_trusted_copy_controls(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bundle = root / "content" / "posts" / "2026-01-01-example"
            (bundle / "source").mkdir(parents=True)
            (bundle / "source" / "rendered-article.html").write_text(
                '<h2 id="h-routing">Routing <button class="heading-copy" '
                'data-anchor="forged" aria-label="Forged" onclick="alert(1)">fake</button></h2>'
                '<table><caption>Routes</caption><thead><tr><th scope="col">Prefix</th></tr></thead>'
                '<tbody><tr><td>2001:db8::/32</td></tr></tbody></table>'
                '<script>alert(1)</script>',
                encoding="utf-8",
            )
            (bundle / "assets").mkdir()
            (bundle / "assets" / "manifest.json").write_text('{"assets": []}', encoding="utf-8")
            post = {
                "id": 77,
                "slug": "example",
                "canonical_url": "https://www.daryllswer.com/example/",
                "bundle_path": "content/posts/2026-01-01-example",
            }
            rights = RENDER.resolve_rights(77, post["canonical_url"], {})
            old_root = RENDER.ROOT
            try:
                RENDER.ROOT = root
                output = RENDER.article_body_html(post, {}, rights)
            finally:
                RENDER.ROOT = old_root

            parsed = RENDER.lxml.html.fragment_fromstring(output, create_parent="div")
            buttons = parsed.xpath('.//button[@class="heading-copy"]')
            self.assertEqual(len(buttons), 1)
            self.assertEqual(buttons[0].get("type"), "button")
            self.assertEqual(buttons[0].get("data-anchor"), "routing")
            self.assertEqual(buttons[0].get("aria-label"), "Copy link to Routing fake section")
            self.assertEqual(buttons[0].get("title"), "Copy link")
            self.assertEqual(parsed.xpath('.//h2[@id="h-routing"]'), [parsed.xpath('.//h2')[0]])
            self.assertFalse(parsed.xpath(".//script|.//*[@onclick]"))
            regions = parsed.xpath('.//div[@class="table-wrap"][@role="region"][@tabindex="0"][@aria-label="Scrollable table: Routes"]')
            self.assertEqual(len(regions), 1)
            self.assertEqual(len(regions[0].xpath("./table")), 1)

    def test_raw_evidence_head_directives_are_removed_but_source_is_untouched(self):
        with tempfile.TemporaryDirectory() as directory:
            page_path = Path(directory) / "evidence.html"
            original = ('<html><head><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=https://evil.test">'
                        '<meta name="robots" content="index"><base href="https://evil.test/"><script>location="https://evil.test"</script>'
                        '</head><body onload="location=\'https://evil.test\'"><a href="jav&#x61;script:alert(1)">unsafe</a>'
                        '<a href="https://evil.test" target="_blank">external</a><form action="https://evil.test">Evidence</form></body></html>')
            page_path.write_text(original, encoding="utf-8")
            RENDER.rewrite_generated_html_seo(page_path, "https://archive.test/evidence.html", "noindex,nofollow", raw_snapshot=True)
            output = page_path.read_text(encoding="utf-8")
            self.assertNotIn('http-equiv="refresh"', output)
            self.assertNotIn("<base", output)
            self.assertNotIn('name="robots" content="index"', output)
            self.assertNotIn("<script", output)
            self.assertNotIn("<form", output)
            self.assertNotIn("onload", output)
            self.assertNotIn("javascript:", output)
            self.assertIn('rel="noopener noreferrer"', output)
            self.assertIn("default-src 'none'", output)
            self.assertIn("Evidence", output)

    def test_homepage_open_graph_url_is_archive_local(self):
        page = RENDER.page_shell(
            "Archive",
            "Archive description",
            "<main>Home</main>",
            "assets/theme.css",
            "",
        )
        self.assertIn(
            '<meta property="og:url" content="https://daryll-swer.github.io/daryllswer.com-archive/">',
            page,
        )
        self.assertNotIn("daryllswer.com/", page)
        self.assertNotIn("swernetworks.com/", page)

    def test_article_open_graph_url_matches_archive_route(self):
        page = RENDER.page_shell(
            "Article",
            "Article description",
            "<main>Article</main>",
            "../../assets/theme.css",
            "posts/example-article/",
        )
        self.assertIn(
            '<meta property="og:url" content="https://daryll-swer.github.io/daryllswer.com-archive/posts/example-article/">',
            page,
        )
        self.assertNotIn("daryllswer.com/", page)
        self.assertNotIn("swernetworks.com/", page)

    def test_validator_rejects_non_archive_open_graph_url(self):
        with tempfile.TemporaryDirectory() as directory:
            page_path = Path(directory) / "index.html"
            page_path.write_text(
                '<html><head><meta property="og:url" content="https://www.daryllswer.com/example/"></head></html>',
                encoding="utf-8",
            )
            errors = []
            with patch.object(VALIDATOR, "ROOT", page_path.parent):
                VALIDATOR.validate_pages_open_graph_url(
                    page_path,
                    "https://daryll-swer.github.io/daryllswer.com-archive/example/",
                    errors,
                )
            self.assertTrue(any("Open Graph URL must be exactly" in error for error in errors))

    def test_validator_rejects_daryllswer_canonical_url(self):
        with tempfile.TemporaryDirectory() as directory:
            page_path = Path(directory) / "index.html"
            page_path.write_text(
                '<html><head><link rel="canonical" href="https://www.daryllswer.com/example/"></head></html>',
                encoding="utf-8",
            )
            errors = []
            with patch.object(VALIDATOR, "ROOT", page_path.parent):
                VALIDATOR.validate_pages_canonical_url(
                    page_path,
                    "https://daryll-swer.github.io/daryllswer.com-archive/example/",
                    errors,
                )
            self.assertTrue(any("canonical URL must be exactly" in error for error in errors))

    def test_validator_rejects_old_homepage_h1(self):
        with tempfile.TemporaryDirectory() as directory:
            page_path = Path(directory) / "index.html"
            page_path.write_text(
                '<main class="home"><h1>daryllswer.com Archive</h1></main>',
                encoding="utf-8",
            )
            errors = []
            with patch.object(VALIDATOR, "ROOT", page_path.parent):
                VALIDATOR.validate_pages_home_h1(page_path, VALIDATOR.PAGES_HOME_TITLE, errors)
            self.assertTrue(any("homepage H1 must be exactly" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
