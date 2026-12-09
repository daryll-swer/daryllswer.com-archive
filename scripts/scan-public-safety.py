#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Daryll Swer
# SPDX-License-Identifier: MIT
"""Scan for obvious secrets and local-only state before public commit/push."""

from __future__ import annotations

import re
import sys
import datetime as dt
import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".cache", ".tmp", ".preview", "__pycache__", ".venv", "node_modules"}
SKIP_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ods", ".xlsx", ".pdf", ".ico", ".zip", ".gz"}

PATTERNS = [
    ("private key block", re.compile(r"-----BEGIN (?:RSA |DSA |EC |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("aws access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github token", re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{36,}\b")),
    ("openai api key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b")),
    ("generic secret assignment", re.compile(r"(?i)\b(?:password|passwd|secret|token|api[_-]?key)\b\s*[:=]\s*['\"]?[A-Za-z0-9_./+=-]{12,}")),
    ("macOS local user path", re.compile(r"/Users/[A-Za-z0-9._-]+/")),
    ("windows local user path", re.compile(r"[A-Za-z]:\\\\Users\\\\[A-Za-z0-9._-]+\\\\")),
    ("cookie header", re.compile(r"(?i)\bcookie\s*:\s*[^\\n]{12,}")),
]

HANDOFF_DOCS = {
    "README.md", "AGENTS.md", "PLANS.md", "IMPLEMENTATION_STATUS.md",
    "ARCHITECTURE.md", "ESCALATION.md", "docs/DECISIONS.md", "docs/HANDOFF.md",
    "docs/PRESERVATION.md",
}
HANDOFF_DIRS = {("docs", "history"), ("maintenance", "backup")}

# Match concrete runtime values, not prose about how to handle private evidence.
FIELD_SEPARATOR = r"[`*]*\s*[:=]\s*"
OPAQUE_ID = r"[`'\"]?(?=[a-z0-9._-]*[0-9])[a-z0-9][a-z0-9._-]{5,}\b"
HANDOFF_PATTERNS = [
    ("personal prompt heading", re.compile(
        r"^\s*(?:>\s*)*#{1,6}[ \t]+Global Codex Instructions(?:[ \t]+#+)?\s*$", re.I,
    )),
    ("UUID or session identifier", re.compile(
        r"(?<![0-9a-f])[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}(?![0-9a-f])"
        r"|\b(?:thread_|sess_|chatcmpl-|conv_)[a-z0-9]{16,}\b"
        r"|\b(?:session|thread|chat|conversation)[ _-](?:id|identifier)" + FIELD_SEPARATOR + OPAQUE_ID,
        re.I,
    )),
    ("worker attribution", re.compile(
        r"\b(?:(?:implementer|explorer|architect)-(?:astra|luna|sol)|visual-terra)\b"
        r"|\b(?:worker|subagent)(?:[ _-](?:id|identifier|name|attribution))?" + FIELD_SEPARATOR
        + r"(?:`@?[a-z0-9][a-z0-9._-]*`|@[a-z0-9][a-z0-9._-]*\b|[a-z0-9]+(?:[-_][a-z0-9]+)+\b)",
        re.I,
    )),
    ("model routing configuration", re.compile(
        r"\bgpt-[0-9]+(?:\.[0-9]+)?-(?:astra|luna|sol|terra)\b"
        r"|\breasoning[ _-]effort" + FIELD_SEPARATOR + r"`?(?:low|medium|high|xhigh|max|ultra)\b",
        re.I,
    )),
    ("private account evidence", re.compile(
        r"\b(?:account|billing|customer)[ _-]id" + FIELD_SEPARATOR + OPAQUE_ID
        + r"|\b(?:account|billing)[ _-]email" + FIELD_SEPARATOR + r"`?[^\s@`]+@[^\s@`]+\.[a-z]{2,}\b"
        r"|\bquota(?:[ _-](?:usage|remaining|used|left))?" + FIELD_SEPARATOR + r"`?[0-9]+(?:\.[0-9]+)?\s*%"
        r"|\b(?:quota|credits?)[ _-]reset(?:[ _-]at)?" + FIELD_SEPARATOR
        + r"`?(?:[0-9]{4}-[0-9]{2}-[0-9]{2}|[0-9]{1,2}:[0-9]{2})\b"
        r"|\b(?:credits?[ _-](?:remaining|balance)|(?:account|billing)[ _-]balance)" + FIELD_SEPARATOR
        + r"`?\$?[0-9]+",
        re.I,
    )),
]


def is_handoff_doc(path: Path) -> bool:
    return path.as_posix() in HANDOFF_DOCS or (
        path.suffix.lower() == ".md" and path.parts[:2] in HANDOFF_DIRS
    )


def iter_files():
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        parts = set(path.relative_to(ROOT).parts)
        if parts & SKIP_DIRS:
            continue
        if path.suffix.lower() in SKIP_EXTS:
            continue
        yield path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-report", action="store_true", help="do not write timestamped docs/PUBLIC_SAFETY.md")
    args = parser.parse_args()
    findings: list[str] = []
    for path in iter_files():
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        relative = path.relative_to(ROOT)
        patterns = PATTERNS + HANDOFF_PATTERNS if is_handoff_doc(relative) else PATTERNS
        for lineno, line in enumerate(text.splitlines(), start=1):
            for name, pattern in patterns:
                if pattern.search(line):
                    findings.append(f"{relative}:{lineno}: {name}")
    if findings:
        report = ["# Public Safety Scan", "", f"Generated: {dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()}", "", "## Result", "", "- Status: failed", f"- Findings: {len(findings)}", "", "## Findings", ""]
        report.extend(f"- {finding}" for finding in findings)
        if not args.no_report:
            (ROOT / "docs" / "PUBLIC_SAFETY.md").write_text("\n".join(report) + "\n", encoding="utf-8")
        print("public-safety scan failed:")
        for finding in findings:
            print(f"- {finding}")
        return 1
    report = [
        "# Public Safety Scan",
        "",
        f"Generated: {dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()}",
        "",
        "## Result",
        "",
        "- Status: passed",
        "- Findings: 0",
        "",
        "No obvious secrets, credentials, cookies, private notes, or local-only paths were found by the pattern scan.",
        "",
        "This is a heuristic scan, not a proof that no sensitive material exists.",
    ]
    if not args.no_report:
        (ROOT / "docs" / "PUBLIC_SAFETY.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("public-safety scan passed: no obvious secrets/local-only state found")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
