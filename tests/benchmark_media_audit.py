# SPDX-FileCopyrightText: 2026 Daryll Swer
# SPDX-License-Identifier: MIT
"""Compare media audit revisions using real decoders and subprocesses, not the network.

Run with locked dependencies: python tests/benchmark_media_audit.py [checkout].
"""

import hashlib
import io
import json
from multiprocessing.reduction import ForkingPickler
from pathlib import Path
import random
import statistics
import sys
import tempfile
import threading
import time
from unittest.mock import patch

from PIL import Image

checkout = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1])
sys.path.insert(0, str((checkout / "scripts").resolve()))
import media_audit


def fixture_png(seed):
    pixels = random.Random(seed).randbytes(1024 * 1024 * 3)
    stream = io.BytesIO()
    Image.frombytes("RGB", (1024, 1024), pixels).save(stream, format="PNG")
    return stream.getvalue()


def fixture_worker(sender, target, args, body):
    url = args[0]

    class Response(io.BytesIO):
        status = 200
        headers = {"Content-Length": str(len(body))}

        def geturl(self):
            return url

    class Headers(dict):
        def get_content_type(self):
            return "image/png"

    class Opener:
        def open(self, request, timeout):
            assert request.get_method() == "GET" and request.full_url == url
            response = Response(body)
            response.headers = Headers(response.headers)
            return response

    with patch.object(media_audit.urllib.request, "build_opener", return_value=Opener()):
        target(sender, *args)


def measure(root, manifest, served):
    original_process = media_audit.run_bounded_process
    original_open = Path.open
    downloads, transfers, reads = [], [], []
    lock = threading.Lock()

    def run_worker(target, args, timeout):
        body = served[args[0]]
        result = original_process(fixture_worker, (target, args, body), timeout)
        with lock:
            downloads.append(args[0])
            transfers.append(len(ForkingPickler.dumps(result)))
        return result

    def count_reads(path, *args, **kwargs):
        if path.suffix == ".png":
            reads.append(path)
        return original_open(path, *args, **kwargs)

    with (
        patch.object(media_audit, "ROOT", root),
        patch.object(media_audit, "run_bounded_process", side_effect=run_worker),
        patch.object(Path, "open", count_reads),
    ):
        start = time.monotonic()
        updates, audit = media_audit._audit_media_impl(manifest)
        seconds = time.monotonic() - start
    assert audit["status"] == "complete" and sorted(downloads) == sorted(served), audit
    assert sorted(item["post_id"] for item in updates) == [1, 2], updates
    return seconds, {
        "requests": len(downloads),
        "bytes_checked": audit["bytes_checked"],
        "worker_result_pickle_bytes": sum(transfers),
        "asset_hash_opens": len(reads),
        "updates": sorted(updates, key=lambda item: item["post_id"]),
    }


def main():
    prefix = "https://www.daryllswer.com/wp-content/uploads/"
    changed, unchanged = prefix + "shared.png", prefix + "unchanged.png"
    old, new, same = (fixture_png(seed) for seed in range(3))
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        posts = []
        for post_id, url, body in [(1, changed, old), (2, changed, old), (3, unchanged, same)]:
            bundle = f"content/posts/2026-01-01-post-{post_id}"
            relative = f"{bundle}/assets/image.png"
            asset = root / relative
            asset.parent.mkdir(parents=True)
            asset.write_bytes(body)
            asset.with_name("manifest.json").write_text(json.dumps({"assets": [{
                "source_url": url, "local_path": relative, "role": "inline",
                "sha256": hashlib.sha256(body).hexdigest(),
            }]}), encoding="utf-8")
            posts.append({"id": post_id, "bundle_path": bundle})
        samples = [measure(root, {"posts": posts}, {changed: new, unchanged: same}) for _ in range(7)]
    seconds, results = zip(*samples)
    assert all(result == results[0] for result in results)
    print(json.dumps({**results[0], "median_seconds": round(statistics.median(seconds), 3)}, indent=2))


if __name__ == "__main__":
    main()
