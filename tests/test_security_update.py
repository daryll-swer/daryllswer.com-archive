# SPDX-FileCopyrightText: 2026 Daryll Swer
# SPDX-License-Identifier: MIT

import base64
import hashlib
import json
import os
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from email.message import Message
from io import StringIO
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import security_update as trial

BASE, HEAD, MERGE = ("a" * 40, "b" * 40, "c" * 40)
BRANCH = "dependabot/pip/group-security-pip-12345678"
SOURCE_HASH, WHEEL_HASH = "1" * 64, "2" * 64
LOCK = ("other==1.2.3 \\\n    --hash=sha256:" + "3" * 64 + "\n"
        "pillow==1.2.4 \\\n    --hash=sha256:" + SOURCE_HASH + " \\\n"
        "    --hash=sha256:" + WHEEL_HASH + "\n    # via -r requirements.in\n")
PINS = "Pillow==1.2.4\nother==1.2.3\n"
MESSAGE = """Update group

---
updated-dependencies:
- dependency-name: pillow
  dependency-version: 1.2.4
  dependency-type: direct:production
  update-type: version-update:semver-patch
  dependency-group: security-pillow
...

Signed-off-by: dependabot[bot] <support@github.com>"""


class SecurityTrialTests(unittest.TestCase):
    """Exercise the actual entry point against a synthetic two-revision repository."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.event = Path(directory.name) / "event"
        self.summary = Path(directory.name) / "summary"
        self.enterContext(patch.dict(os.environ, GITHUB_SHA=BASE, GITHUB_EVENT_PATH=str(self.event),
                                   GITHUB_STEP_SUMMARY=str(self.summary), GH_TOKEN="fixture"))
        self.connection = self.enterContext(patch.object(trial.http.client, "HTTPSConnection"))
        self.conn = self.connection.return_value
        self.conn.getresponse.side_effect = self.response
        self.calls = []
        origin = {"full_name": trial.REPO}
        self.run = dict(event="pull_request", path=".github/workflows/ci.yml", id=30, run_attempt=1,
                        status="completed", conclusion="success", head_branch=BRANCH, head_sha=HEAD,
                        head_repository=origin, repository=origin, actor=dict(login="dependabot[bot]"),
                        pull_requests=[dict(number=42, head=dict(sha=HEAD), base=dict(sha=BASE))])
        self.pr = dict(number=42, state="open", draft=False, user=dict(login="dependabot[bot]", type="Bot"),
                       head=dict(repo=origin, ref=BRANCH, sha=HEAD), base=dict(repo=origin, ref="main", sha=BASE),
                       changed_files=2, commits=1, mergeable=True, merge_commit_sha=MERGE)
        self.commit = dict(sha=HEAD, parents=[dict(sha=BASE)], author=dict(login="dependabot[bot]"),
                           committer=dict(login="web-flow"),
                           commit=dict(message=MESSAGE, verification=dict(verified=True, reason="valid")))
        self.job = dict(name="verify", conclusion="success", head_sha=HEAD,
                        steps=[dict(name=step, conclusion="success") for step in (
                            "Verify checkout " + MERGE + " for PR 42", "Install hash-locked dependencies",
                            "Verify lock, compilation and regressions", "Verify offline mirror and public safety",
                            "Deterministic isolated render")])
        self.routes = {
            "pulls/42": self.pr, "commits/" + HEAD: self.commit,
            "git/commits/" + MERGE: dict(sha=MERGE, parents=[dict(sha=BASE), dict(sha=HEAD)]),
            "git/ref/heads/main": dict(object=dict(sha=BASE)),
            "actions/runs/30/attempts/1/jobs": dict(total_count=1, jobs=[self.job]),
            f"actions/workflows/ci.yml/runs?event=pull_request&head_sha={HEAD}&per_page=1":
                dict(workflow_runs=[self.run.copy()]),
        }
        self.tree(BASE, PINS.replace("1.2.4", "1.2.2"), LOCK.replace("1.2.4", "1.2.2").replace(WHEEL_HASH, "4" * 64))
        self.tree(HEAD, PINS, LOCK)
        self.advisory = dict(ghsa_id="GHSA-abcd-abcd-abcd", type="reviewed", withdrawn_at=None, vulnerabilities=[
            dict(package=dict(name="Pillow", ecosystem="pip"), first_patched_version="1.2.4",
                 vulnerable_version_range=">= 1.0.0, < 1.2.4")])
        self.old = [self.advisory]
        self.new = []
        self.unreviewed = []
        self.malware = []
        self.release = dict(info=dict(name="Pillow", version="1.2.4", yanked=False), vulnerabilities=[],
                            urls=[dict(yanked=False, digests=dict(sha256=h)) for h in (SOURCE_HASH, WHEEL_HASH)])

    def tree(self, rev, pins, lock):
        entries = [dict(path="scripts", type="tree", mode="040000", sha="5" * 40)]
        for name, content in (("requirements.in", pins), ("requirements-lock.txt", lock)):
            data = content.encode()
            oid = hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()
            entries.append(dict(path=name, type="blob", mode="100644", sha=oid))
            self.routes["git/blobs/" + oid] = dict(sha=oid, encoding="base64", content=base64.encodebytes(data).decode())
        self.routes["git/trees/" + rev] = dict(truncated=False, tree=entries)

    def response(self):
        host = self.connection.call_args.args[0]
        method, path = self.conn.request.call_args.args
        self.assertEqual(method, "GET")
        self.calls.append(path)
        prefix = "/repos/daryll-swer/daryllswer.com-archive/"
        auth = self.conn.request.call_args.kwargs["headers"].get("Authorization")
        if path.startswith(prefix):
            self.assertEqual(host, "api.github.com")
            self.assertEqual(auth, "Bearer fixture")
            value = self.routes[path.removeprefix(prefix)]
        else:
            self.assertIsNone(auth)
            value = {
                ("api.github.com", "/advisories?type=reviewed&ecosystem=pip&affects=pillow%401.2.2&per_page=100"): self.old,
                ("api.github.com", "/advisories?type=reviewed&ecosystem=pip&affects=pillow%401.2.4&per_page=100"): self.new,
                ("api.github.com", "/advisories?type=unreviewed&ecosystem=pip&affects=pillow%401.2.4&per_page=100"): self.unreviewed,
                ("api.github.com", "/advisories?type=malware&ecosystem=pip&affects=pillow%401.2.4&per_page=100"): self.malware,
                ("pypi.org", "/pypi/pillow/1.2.4/json"): self.release,
            }[(host, path)]
        if callable(value):
            value = value()
        response = Mock(status=200, headers=Message())
        response.headers["Content-Type"] = "application/json; charset=utf-8"
        response.read.return_value = json.dumps(value).encode()
        return response

    def execute(self, eligible=False, status=0):
        self.event.write_text(json.dumps({"workflow_run": self.run}))
        with redirect_stdout(StringIO()):
            self.assertEqual(trial.main(), status)
        result = self.summary.read_text()
        self.assertIn("Eligible in dry run only" if eligible else "Manual review", result)
        self.assertEqual("Eligible" in result, eligible)
        self.assertIn("No approval, merge or deployment performed", result)
        self.assertNotIn("fixture", result)
        return result

    def test_security_update_reports_exact_evidence_without_writes(self):
        result = self.execute(eligible=True)
        for value in ("pillow 1.2.2 to 1.2.4", "GHSA-abcd-abcd-abcd", "PR #42", BASE, HEAD, MERGE, "/30/attempts/1"):
            self.assertIn(value, result)
        self.assertEqual(self.calls.count(f"/repos/{trial.REPO}/pulls/42"), 2)

    def test_empty_association_needs_independent_merge_and_pr_evidence(self):
        self.run["pull_requests"] = []
        self.execute(eligible=True)
        self.job["steps"][0]["name"] = "Verify checkout " + MERGE
        self.execute()

    def test_routine_update_even_when_it_would_fix_an_advisory(self):
        for line in ("", "  dependency-group: routine", "  dependency-group: security-nh3",
                     "  dependency-group: security-pillow\n- dependency-name: lxml"):
            self.commit["commit"]["message"] = MESSAGE.replace("  dependency-group: security-pillow", line)
            self.assertIn("group", self.execute())

    def test_identity_and_ci_gates(self):
        for record, key, wrong in (
            (self.run, "event", "push"), (self.run, "path", ".github/workflows/other.yml"),
            (self.run, "head_repository", {"full_name": "fork/project"}), (self.run, "conclusion", "failure"),
            (self.run, "actor", dict(login="other")), (self.run["pull_requests"][0], "number", 41),
            (self.pr["user"], "login", "dependabot"),
            (self.pr, "draft", True), (self.pr["base"], "ref", "other"), (self.pr["head"], "sha", BASE),
            (self.pr, "commits", 2), (self.pr, "mergeable", None), (self.commit["author"], "login", "other"),
            (self.commit["committer"], "login", "other"), (self.commit["commit"]["verification"], "verified", False),
            (self.commit, "parents", [dict(sha=MERGE)]), (self.job, "conclusion", "cancelled"),
            (self.job["steps"][0], "name", "Verify checkout " + HEAD + " for PR 42"),
            (self.job["steps"][-1], "conclusion", "skipped"),
            (self.routes["git/commits/" + MERGE], "parents", [dict(sha=BASE), dict(sha=BASE)]),
        ):
            with self.subTest(key=key, wrong=wrong), patch.dict(record, {key: wrong}):
                self.execute()

    def test_stale_at_final_recheck(self):
        self.routes["git/ref/heads/main"]["object"]["sha"] = HEAD
        self.assertIn("changed", self.execute())
        latest = next(v for k, v in self.routes.items() if k.startswith("actions/workflows/"))
        latest["workflow_runs"][0]["run_attempt"] = 2
        self.assertIn("superseded", self.execute())
        latest["workflow_runs"][0]["run_attempt"] = 1
        self.routes["pulls/42"] = iter([self.pr, dict(self.pr, state="closed")]).__next__
        self.assertIn("mergeable", self.execute())

    def test_tree_modes_and_blob_contents(self):
        data = self.routes["git/trees/" + HEAD]
        for entry, field, wrong in ((data, "truncated", True), (data["tree"][0], "sha", HEAD),
                                    (data["tree"][1], "mode", "120000")):
            with self.subTest(field=field), patch.dict(entry, {field: wrong}):
                self.execute()
        self.routes["git/blobs/" + data["tree"][1]["sha"]]["content"] = ""
        self.assertIn("Blob", self.execute())

    def test_reject_extra_pin_lock_changes_and_bad_hashes(self):
        for pins, lock in (
            (PINS + "extra==3.0.0\n", LOCK), (PINS, LOCK.replace("other==1.2.3", "other==1.2.4")),
            (PINS, LOCK.replace("1.2.4", "1.2.5")), (PINS, LOCK + "--extra-index-url invalid\n"),
            (PINS, LOCK.replace(SOURCE_HASH, WHEEL_HASH)), (PINS, LOCK.replace(SOURCE_HASH, "f" * 64)),
            (PINS, LOCK.replace("sha256:", "md5:")), (PINS, LOCK.replace("    --hash", "    --other")),
        ):
            with self.subTest(pins=pins, lock=lock):
                self.tree(HEAD, pins, lock)
                self.execute()

    def test_same_major_stable_direct_pins_only(self):
        for target in ("2.0.0", "1.2.3", "1.2.4", "1.3.0rc1", "1.3.0+local", "1.3.0\n--pre"):
            with self.subTest(version=target), self.assertRaises(trial.ManualReview):
                trial.pin_change(PINS, PINS.replace("1.2.4", target))
        for package in ("pillow", "jsonschema", "nh3", "lxml"):
            self.assertEqual(trial.pin_change(f"{package}==1.2.0\n", f"{package}==1.3.0\n"),
                             (package, "1.2.0", "1.3.0"))
        with self.assertRaises(trial.ManualReview):
            trial.pin_change("other==1.0.0\n", "other==1.0.1\n")

    def test_advisory_or_release_not_verified(self):
        for record, key, wrong in (
            (self.advisory, "withdrawn_at", "2026-01-01T00:00:00Z"), (self.advisory, "type", "unreviewed"),
            (self.advisory["vulnerabilities"][0], "first_patched_version", None),
            (self.advisory["vulnerabilities"][0], "first_patched_version", "1.3.0"),
            (self.advisory["vulnerabilities"][0]["package"], "ecosystem", "npm"),
            (self.release["info"], "name", "other"), (self.release["info"], "version", "2.0.0"),
            (self.release["urls"][0], "yanked", True), (self.release, "vulnerabilities", ["advisory"]),
        ):
            with self.subTest(field=key), patch.dict(record, {key: wrong}):
                self.execute()
        self.new.append(self.advisory)
        self.assertIn("still", self.execute())
        self.old.clear()
        self.assertIn("No matching", self.execute())

    def test_wrong_or_ambiguous_advisory_range_cannot_supply_the_fix(self):
        entry = self.advisory["vulnerabilities"][0]
        for affected in ("< 1.1.0", "<= 1.2.4", "!= 1.1.0", ">= 1.2.3, < 1.2.4"):
            with self.subTest(affected=affected), patch.dict(entry, vulnerable_version_range=affected):
                self.execute()
        self.advisory["vulnerabilities"] = [
            dict(entry, vulnerable_version_range="< 1.2.3", first_patched_version="1.2.3"),
            dict(entry, vulnerable_version_range=">= 1.2.3, < 1.2.4"),
        ]
        self.assertIn("ambiguous", self.execute())

    def test_every_target_advisory_class_blocks(self):
        for kind in ("unreviewed", "malware"):
            with self.subTest(kind=kind), patch.object(self, kind, [dict(self.advisory, type=kind)]):
                self.assertIn("still", self.execute())

    def test_network_failure_and_malformed_evidence_never_qualify(self):
        for error in (TimeoutError("private detail"), OSError("private detail"), KeyError("private detail")):
            with patch.object(self.conn, "getresponse", side_effect=error):
                self.assertNotIn("private detail", self.execute(status=1))
        with patch.object(self.conn, "getresponse", return_value=Mock(status=302)):
            self.execute(status=1)

    def test_installed_dry_run_boundary(self):
        workflows = ROOT / ".github/workflows"
        workflow = (workflows / "security-update-dry-run.yml").read_text()
        self.assertIn('workflows: ["Read-only CI"]', workflow)
        self.assertIn("ref: " + "$" + "{{ github.sha }}", workflow)
        self.assertIn("persist-credentials: false", workflow)
        self.assertNotRegex(workflow, "write|workflow_dispatch|pull_request_target|secrets[.]")
        self.assertEqual(re.findall(r"^ +run: (.*)$", workflow, re.M), ["python3 -IB scripts/security_update.py"])
        self.assertEqual(len(re.findall(r"uses: actions/checkout@[0-9a-f]{40}", workflow)), 1)
        self.assertEqual(workflow.count("uses:"), 1)
        ci = (workflows / "ci.yml").read_text()
        for step in self.job["steps"]:
            name = step["name"].replace(MERGE, "${{ github.sha }}").replace("PR 42", "PR ${{ github.event.number }}")
            self.assertIn("name: " + name, ci)
        config = (ROOT / ".github/dependabot.yml").read_text()
        for package in trial.PACKAGES:
            self.assertIn(f"security-{package}:\n        applies-to: security-updates\n", config)


if __name__ == "__main__":
    unittest.main()
