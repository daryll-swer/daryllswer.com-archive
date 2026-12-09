# SPDX-FileCopyrightText: 2026 Daryll Swer
# SPDX-License-Identifier: MIT

from __future__ import annotations

import importlib.util
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "scan-public-safety.py"
SPEC = importlib.util.spec_from_file_location("scan_public_safety", SCRIPT)
assert SPEC and SPEC.loader
SCANNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)

SYNTHETIC_UUID = "01234567-89ab-4cde-8f01-23456789abcd"


class HandoffPrivacyTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def write(self, relative: str, text: str) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + "\n", encoding="utf-8")

    def scan(self, *, report: bool = False) -> tuple[int, str]:
        output = io.StringIO()
        args = [str(SCRIPT)] if report else [str(SCRIPT), "--no-report"]
        with patch.object(SCANNER, "ROOT", self.root), patch.object(sys, "argv", args), redirect_stdout(output):
            status = SCANNER.main()
        return status, output.getvalue()

    def test_concrete_evidence_reports_only_category_and_location(self) -> None:
        path = "docs/history/archive.md"
        evidence = [
            ("> ## Global Codex Instructions ##", "personal prompt heading"),
            (f"Continuation: `{SYNTHETIC_UUID.upper()}`", "UUID or session identifier"),
            ("Session ID: `example-001xyz`", "UUID or session identifier"),
            ("Evidence: `thread_Example000000000000`", "UUID or session identifier"),
            ("**Worker attribution**: @sample-worker", "worker attribution"),
            ("Reviewer route: `architect-luna`", "worker attribution"),
            ("Selected `gpt-0.0-sol`", "model routing configuration"),
            ("`reasoning_effort = medium`", "model routing configuration"),
            ("Account ID: `sample-0001`", "private account evidence"),
            ("Billing email: `sample@example.invalid`", "private account evidence"),
            ("Quota remaining: `27.5%`", "private account evidence"),
            ("Quota reset at: 03:41 UTC", "private account evidence"),
            ("Credit balance: $12.34", "private account evidence"),
        ]
        self.write(path, "# Archive\n\n" + "\n".join(line for line, _ in evidence))

        status, output = self.scan(report=True)
        expected = [f"- {path}:{index}: {category}" for index, (_, category) in enumerate(evidence, start=3)]
        self.assertEqual(status, 1)
        self.assertEqual(output.splitlines(), ["public-safety scan failed:", *expected])
        report = (self.root / "docs/PUBLIC_SAFETY.md").read_text(encoding="utf-8")
        self.assertEqual(report.split("## Findings\n\n")[1].splitlines(), expected)
        for line, _ in evidence:
            self.assertNotIn(line, report)

    def test_scope_is_limited_to_maintained_handoff_markdown(self) -> None:
        in_scope = {
            "README.md", "AGENTS.md", "PLANS.md", "IMPLEMENTATION_STATUS.md",
            "ARCHITECTURE.md", "ESCALATION.md", "docs/DECISIONS.md",
            "docs/HANDOFF.md", "docs/PRESERVATION.md", "docs/history/nested/checkpoint.md",
            "maintenance/backup/README.md", "maintenance/backup/guides/recovery.md",
        }
        out_of_scope = {
            "content/posts/example/index.md", "content/AGENTS.md", "docs/posts/example/index.html",
            "docs/history/data.json", "docs/history-old/note.md", "maintenance/backup/template.yml",
            "maintenance/backup-old/note.md",
        }
        for path in in_scope | out_of_scope:
            self.write(path, SYNTHETIC_UUID)

        status, output = self.scan()
        self.assertEqual(status, 1)
        self.assertCountEqual(
            output.splitlines()[1:],
            [f"- {path}:1: UUID or session identifier" for path in in_scope],
        )
        self.assertFalse((self.root / "docs/PUBLIC_SAFETY.md").exists())

    def test_policy_prose_placeholders_and_public_refs_pass(self) -> None:
        self.write("PLANS.md", "\n".join([
            "See the global Codex instructions for model routing policy.",
            "Never keep a session ID, worker attribution or private account evidence here.",
            "Session ID: SESSION_ID",
            "Account ID: <ACCOUNT_ID>",
            "Worker attribution: record only public results.",
            "No paid overage. Do not change account billing or quotas.",
            "If quota remaining drops below 10%, stop and record the next action.",
            "Check [CI](https://github.com/example/archive/actions/runs/1234567890).",
            "Published ref: `0123456789abcdef0123456789abcdef01234567`.",
            "Documentation: [previous plan](docs/history/PLANS-through-2099-01-01.md).",
        ]))

        self.assertEqual(self.scan()[0], 0)

    def test_existing_secret_rules_still_apply_outside_handoff_scope(self) -> None:
        path = "content/posts/example/index.md"
        self.write(path, "Example key: " + "AK" + "IA" + "0" * 16)

        status, output = self.scan()
        self.assertEqual(status, 1)
        self.assertEqual(output.splitlines()[1:], [f"- {path}:1: aws access key"])


if __name__ == "__main__":
    unittest.main()
