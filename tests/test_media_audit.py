from __future__ import annotations

import ast
import hashlib
import io
import json
import tempfile
import unittest
import sys
import time
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from PIL import Image
from media_audit import MAX_FILE_BYTES, audit_media, safe_asset_path
import media_audit


def slow_child(sender, value: str) -> None:
    time.sleep(5)
    sender.send(value)


def echo_child(sender, value: str) -> None:
    sender.send(value)


def nested_child(sender, value: str) -> None:
    sender.send(media_audit.run_bounded_process(echo_child, (value,), 2))


def fetch_result(data: bytes) -> tuple[str, int, None]:
    return hashlib.sha256(data).hexdigest(), len(data), None


def fake_media_fetch(sender) -> None:
    sender.send(fetch_result(png_bytes("blue")))


def nonempty_audit_child(sender, root: str, manifest: dict) -> None:
    media_audit.ROOT = Path(root)

    def fetch(url: str, deadline: float, max_bytes: int):
        return media_audit.run_bounded_process(fake_media_fetch, (), 2)

    media_audit._fetch_image_bounded = fetch
    sender.send(media_audit._audit_media_impl(manifest))


def png_bytes(colour: str = "red", size: tuple[int, int] = (3, 2)) -> bytes:
    image = Image.new("RGB", size, colour)
    stream = io.BytesIO()
    image.save(stream, format="PNG")
    return stream.getvalue()


class PillowBoundaryTests(unittest.TestCase):
    def test_archive_scripts_do_not_import_pillow_image_math(self) -> None:
        # GHSA-rr9w-vmjp-9cg9 affects arithmetic, not ordinary image decoding.
        # Check direct imports, including aliases, without exercising the defect.
        scripts = Path(__file__).resolve().parents[1] / "scripts"
        for path in scripts.rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_bytes(), filename=str(path))):
                if isinstance(node, ast.Import):
                    names = [item.name for item in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [f"{node.module}.{item.name}" for item in node.names]
                else:
                    continue
                for name in names:
                    self.assertNotIn(
                        ".".join(name.split(".")[:2]),
                        {"PIL.ImageMath", "PIL._imagingmath", "PIL.*"},
                        f"{path.name}:{node.lineno}: review Pillow arithmetic before use",
                    )


class MediaAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.patcher = mock.patch.object(media_audit, "ROOT", self.root)
        self.patcher.start()

    def tearDown(self) -> None:
        self.patcher.stop()
        self.temp.cleanup()

    def add_asset(self, post_id: int, url: str, data: bytes, name: str = "media.png") -> dict:
        bundle = f"content/posts/2026-01-0{post_id}-post{post_id}"
        target = self.root / bundle / "assets" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        record = {
            "source_url": url,
            "local_path": f"{bundle}/assets/{name}",
            "role": "inline",
            "sha256": hashlib.sha256(data).hexdigest(),
        }
        manifest_path = self.root / bundle / "assets" / "manifest.json"
        manifest_path.write_text(json.dumps({"post_id": post_id, "assets": [record]}), encoding="utf-8")
        return {"id": post_id, "bundle_path": bundle}

    def fetch_bytes(
        self, body: bytes, content_type: str,
        url: str = "https://www.daryllswer.com/wp-content/uploads/image.png",
        *, content_length: int | None = None, worker=None,
    ) -> tuple[str, int] | None:
        class Headers:
            def get_content_type(self) -> str:
                return content_type.split(";", 1)[0]

            def get(self, name: str):
                return str(content_length) if name == "Content-Length" and content_length is not None else None

        class Response:
            status = 200
            headers = Headers()

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return None

            def geturl(self) -> str:
                return url

            def read1(self, size: int) -> bytes:
                nonlocal body
                result, body = body[:size], body[size:]
                return result

        class Opener:
            def open(self, request, timeout):
                if request.get_method() != "GET":
                    raise AssertionError("media audit must issue a full GET")
                if request.get_header("If-none-match") or request.get_header("If-modified-since"):
                    raise AssertionError("media audit must not use REST conditional validators")
                if not request.get_header("Cache-control"):
                    raise AssertionError("media audit must request cache revalidation")
                if request.get_header("Accept") != "*/*":
                    raise AssertionError("media audit must match synchroniser representation negotiation")
                if request.get_header("User-agent") != "daryllswer-com-archive-sync/1.0 (+https://www.daryllswer.com/)":
                    raise AssertionError("media audit must match synchroniser user agent")
                return Response()

        with mock.patch.object(media_audit.urllib.request, "build_opener", return_value=Opener()):
            deadline = time.monotonic() + 2
            if worker is not None:
                return media_audit._fetch_process_entry(worker, url, deadline, 1024 * 1024)
            return media_audit._read_image(url, deadline, media_audit.ByteBudget(1024 * 1024))

    def test_same_url_is_fetched_once_and_updates_every_shared_asset(self) -> None:
        url = "https://www.daryllswer.com/wp-content/uploads/shared.png"
        old = png_bytes("red")
        new = png_bytes("blue")
        posts = [self.add_asset(1, url, old), self.add_asset(2, url, old)]
        with mock.patch.object(media_audit, "_fetch_image_bounded", return_value=fetch_result(new)) as fetch:
            updates, audit = media_audit._audit_media_impl({"posts": posts})
        fetch.assert_called_once()
        self.assertEqual(audit["status"], "complete")
        self.assertEqual(len(updates), 2)
        self.assertEqual({item["post_id"] for item in updates}, {1, 2})
        self.assertEqual(audit["bytes_checked"], len(new))
        self.assertTrue(all("bytes" not in item for item in updates))

    def test_duplicate_path_is_hashed_once_but_both_records_are_checked(self) -> None:
        url = "https://www.daryllswer.com/wp-content/uploads/duplicate.png"
        data = png_bytes()
        post = self.add_asset(1, url, data)
        path = safe_asset_path(post["bundle_path"], "assets/manifest.json")
        manifest = json.loads(path.read_text(encoding="utf-8"))
        record = manifest["assets"][0]
        duplicate = {**record, "role": "linked-media"}
        manifest["assets"].append(duplicate)
        path.write_text(json.dumps(manifest), encoding="utf-8")
        with (
            mock.patch.object(media_audit, "_fetch_image_bounded", return_value=fetch_result(png_bytes("blue"))) as fetch,
            mock.patch.object(media_audit.hashlib, "file_digest", wraps=hashlib.file_digest) as hash_file,
        ):
            updates, audit = media_audit._audit_media_impl({"posts": [post]})
        fetch.assert_called_once()
        hash_file.assert_called_once()
        self.assertEqual(audit["status"], "complete")
        self.assertEqual(len(updates), 2)
        self.assertTrue(all(item["old_sha256"] == record["sha256"] for item in updates))
        for field, value, message in (
            ("sha256", "0" * 64, "hash does not match"),
            ("source_url", "https://example.com/image.png", "is not approved HTTPS"),
        ):
            with self.subTest(field=field):
                manifest["assets"][1] = {**duplicate, field: value}
                path.write_text(json.dumps(manifest), encoding="utf-8")
                with (
                    mock.patch.object(media_audit, "_fetch_image_bounded") as fetch,
                    self.assertRaisesRegex(ValueError, message),
                ):
                    media_audit._audit_media_impl({"posts": [post]})
                fetch.assert_not_called()

    def test_unchanged_bytes_produce_no_updates(self) -> None:
        url = "https://www.daryllswer.com/wp-content/uploads/same.png"
        data = png_bytes()
        posts = [self.add_asset(1, url, data)]
        with mock.patch.object(media_audit, "_fetch_image_bounded", return_value=fetch_result(data)):
            updates, audit = media_audit._audit_media_impl({"posts": posts})
        self.assertEqual(updates, [])
        self.assertEqual(audit["changed_assets"], 0)
        self.assertEqual(audit["bytes_checked"], len(data))

    def test_mixed_media_failure_marks_whole_audit_incomplete(self) -> None:
        posts = [
            self.add_asset(1, "https://www.daryllswer.com/wp-content/uploads/ok.png", png_bytes()),
            self.add_asset(2, "https://www.daryllswer.com/wp-content/uploads/bad.png", png_bytes()),
        ]
        def fetch(url: str, deadline: float, max_bytes: int):
            if url.endswith("bad.png"):
                return None, 0, "ValueError: HTTP 403"
            return fetch_result(png_bytes("blue"))
        with mock.patch.object(media_audit, "_fetch_image_bounded", side_effect=fetch):
            updates, audit = media_audit._audit_media_impl({"posts": posts})
        self.assertEqual(audit["status"], "incomplete")
        self.assertEqual(len(audit["failures"]), 1)
        self.assertEqual(len(updates), 1)  # Observation is retained; the action planner must clear it.

    def test_failed_download_and_worker_timeout_consume_full_reservations(self) -> None:
        posts = [
            self.add_asset(i, f"https://www.daryllswer.com/wp-content/uploads/{i}.png", png_bytes())
            for i in range(1, 4)
        ]

        def fetch(url: str, deadline: float, max_bytes: int):
            if url.endswith("/1.png"):
                return None, 0, "ValueError: incomplete response"
            raise TimeoutError("worker process terminated")

        with (
            mock.patch.object(media_audit, "MAX_TOTAL_BYTES", 2 * MAX_FILE_BYTES),
            mock.patch.object(media_audit, "_fetch_image_bounded", side_effect=fetch) as request,
        ):
            updates, audit = media_audit._audit_media_impl({"posts": posts})
        self.assertEqual(request.call_count, 2)
        self.assertEqual(updates, [])
        self.assertEqual(audit["status"], "incomplete")
        self.assertEqual(audit["checked_urls"], 0)
        self.assertEqual(audit["bytes_checked"], 0)
        self.assertEqual({failure["error"] for failure in audit["failures"]}, {
            "ValueError: incomplete response",
            "TimeoutError: worker process terminated",
            "aggregate media byte limit reached",
        })

    def test_expired_audit_reports_unsubmitted_urls(self) -> None:
        url = "https://www.daryllswer.com/wp-content/uploads/unsubmitted.png"
        posts = [self.add_asset(1, url, png_bytes())]
        with (
            mock.patch.object(media_audit, "DEADLINE_SECONDS", 0),
            mock.patch.object(media_audit, "_fetch_image_bounded") as fetch,
        ):
            updates, audit = media_audit._audit_media_impl({"posts": posts})
        fetch.assert_not_called()
        self.assertEqual(updates, [])
        self.assertEqual(audit["status"], "incomplete")
        self.assertEqual(audit["checked_urls"], 0)
        self.assertEqual(audit["failures"][0]["source_url"], url)

    def test_unapproved_host_and_nondefault_port_are_rejected(self) -> None:
        for url in (
            "https://example.com/wp-content/uploads/a.png",
            "https://www.daryllswer.com:444/wp-content/uploads/a.png",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                media_audit._read_image(url, 10**12, media_audit.ByteBudget(100))

    def test_real_fetch_path_decodes_allowlisted_png_and_hashes_all_served_bytes(self) -> None:
        expected = png_bytes() + b"trailing bytes not required by the decoder"
        self.assertEqual(self.fetch_bytes(expected, "image/png", content_length=len(expected)), fetch_result(expected)[:2])

    def test_fetch_worker_sends_digest_and_count_or_error_only(self) -> None:
        expected = png_bytes()
        sender = mock.Mock()
        self.fetch_bytes(expected, "image/png", worker=sender)
        sender.send.assert_called_once_with(fetch_result(expected))
        sender.close.assert_called_once()
        sender.reset_mock()
        self.fetch_bytes(expected, "image/jpeg", worker=sender)
        sender.send.assert_called_once_with((None, 0, "ValueError: image MIME type does not match decoded raster format"))
        sender.close.assert_called_once()

    def test_decodable_prefix_is_rejected_if_response_is_incomplete(self) -> None:
        data = png_bytes()
        with self.assertRaisesRegex(ValueError, "does not match Content-Length"):
            self.fetch_bytes(data, "image/png", content_length=len(data) + 1)

    def test_real_fetch_path_rejects_html_malformed_and_unsafe_formats(self) -> None:
        tiff = io.BytesIO()
        with Image.new("RGB", (3, 2)) as image:
            image.save(tiff, format="TIFF")
        with self.assertRaisesRegex(ValueError, "invalid or unsafe image"):
            self.fetch_bytes(tiff.getvalue(), "image/png")
        with self.assertRaisesRegex(ValueError, "unsupported image MIME"):
            self.fetch_bytes(b"<html>denied</html>", "text/html")
        with self.assertRaisesRegex(ValueError, "invalid or unsafe image"):
            self.fetch_bytes(b"not an image", "image/png")
        with self.assertRaisesRegex(ValueError, "unsupported image MIME"):
            self.fetch_bytes(b"%!PS-Adobe-3.0 EPSF-3.0", "application/postscript")
        with self.assertRaisesRegex(ValueError, "does not match"):
            self.fetch_bytes(png_bytes(), "image/jpeg")

    def test_real_fetch_path_enforces_download_byte_limit(self) -> None:
        with mock.patch.object(media_audit, "MAX_FILE_BYTES", 16):
            with self.assertRaisesRegex(ValueError, "exceeds byte limit"):
                self.fetch_bytes(b"x" * 17, "image/png")

    def test_dimension_and_axis_ceiling_rejects_unsafe_raster(self) -> None:
        with mock.patch.object(media_audit, "MAX_IMAGE_PIXELS", 5):
            with self.assertRaisesRegex(ValueError, "dimensions are unsafe"):
                self.fetch_bytes(png_bytes(size=(3, 2)), "image/png")
        with mock.patch.object(media_audit, "MAX_IMAGE_AXIS", 2):
            with self.assertRaisesRegex(ValueError, "dimensions are unsafe"):
                self.fetch_bytes(png_bytes(size=(3, 2)), "image/png")

    def test_exact_reviewed_ripe_image_url_is_approved_not_the_host(self) -> None:
        ripe_url = "https://www.ripe.net/about-us/press-centre/IPv6Chart_2015.png"
        self.assertTrue(media_audit.is_approved_media_url(ripe_url))
        self.assertFalse(media_audit.is_approved_media_url("https://www.ripe.net/about-us/press-centre/other.png"))
        data = png_bytes("blue")
        self.assertEqual(self.fetch_bytes(data, "image/png", ripe_url), fetch_result(data)[:2])

    def test_oversized_archived_file_is_rejected_before_network(self) -> None:
        url = "https://www.daryllswer.com/wp-content/uploads/large.png"
        post = self.add_asset(1, url, png_bytes())
        path = safe_asset_path(post["bundle_path"], "assets/media.png")
        with path.open("ab") as stream:
            stream.truncate(MAX_FILE_BYTES + 1)
        with self.assertRaisesRegex(ValueError, "hash does not match"):
            media_audit._audit_media_impl({"posts": [post]})

    def test_asset_symlink_path_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            safe_asset_path("content/posts/2026-01-01-safe", "assets/../../outside")

    def test_media_audit_process_is_killed_at_absolute_deadline(self) -> None:
        started = time.monotonic()
        with self.assertRaisesRegex(TimeoutError, "worker process terminated"):
            media_audit.run_bounded_process(slow_child, ("ignored",), 0.1)
        self.assertLess(time.monotonic() - started, 3)

    def test_audit_worker_can_spawn_bounded_request_child(self) -> None:
        self.assertEqual(media_audit.run_bounded_process(nested_child, ("nested-ok",), 4), "nested-ok")

    def test_audit_entrypoint_runs_clean_empty_inventory_in_bounded_process(self) -> None:
        updates, audit = audit_media({"posts": []}, root=self.root)
        self.assertEqual(updates, [])
        self.assertEqual(audit["status"], "complete")

    def test_nonempty_audit_runs_through_nested_process_and_updates_shared_path(self) -> None:
        url = "https://www.daryllswer.com/wp-content/uploads/process.png"
        post = self.add_asset(1, url, png_bytes("red"))
        updates, audit = media_audit.run_bounded_process(
            nonempty_audit_child,
            (str(self.root), {"posts": [post]}),
            10,
        )
        self.assertEqual(audit["status"], "complete")
        self.assertEqual(len(updates), 1)
        self.assertEqual(updates[0]["new_sha256"], hashlib.sha256(png_bytes("blue")).hexdigest())


if __name__ == "__main__":
    unittest.main()
