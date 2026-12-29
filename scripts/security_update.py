# SPDX-FileCopyrightText: 2026 Daryll Swer
# SPDX-License-Identifier: MIT
"""Read-only Dependabot security trial. No merge, approval or dispatch path."""

from __future__ import annotations

import base64
import hashlib
import http.client
import json
import operator
import os
import re
from pathlib import Path

REPO = "daryll-swer/daryllswer.com-archive"
API = "api.github.com"
BOT = "dependabot[bot]"
PACKAGES = {"jsonschema", "lxml", "nh3", "pillow"}
PINS = "requirements.in"
LOCK = "requirements-lock.txt"
LIMIT = 4 * 1024 * 1024
VERSION = r"(?:0|[1-9][0-9]{0,5})(?:\.(?:0|[1-9][0-9]{0,5})){2}"


class ManualReview(Exception):
    """A policy refusal with a fixed, safe explanation for the run summary."""


def require(condition, reason: str) -> None:
    if not condition:
        raise ManualReview(reason)


def sha(value: str) -> str:
    require(re.fullmatch("[0-9a-f]{40}", value), "Invalid Git object ID.")
    return value


def get(host: str, path: str) -> dict | list:
    """Fixed origins and bounded GETs only. HTTPSConnection never follows redirects."""
    require(host in {API, "pypi.org"} and path.startswith("/"), "Unexpected API origin.")
    headers = {"User-Agent": "daryllswer-archive-security-trial"}
    if host == API and path.startswith(f"/repos/{REPO}/"):
        headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    conn = http.client.HTTPSConnection(host, timeout=15)
    try:
        conn.request("GET", path, headers=headers)
        response = conn.getresponse()
        if response.status != 200 or response.headers.get_content_type() != "application/json":
            raise ValueError("Unexpected API response")
        raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError("Oversized API response")
        return json.loads(raw)
    finally:
        conn.close()


def repo(path: str) -> dict:
    return get(API, f"/repos/{REPO}/{path}")


def root_files(revision: str) -> dict:
    result = repo(f"git/trees/{sha(revision)}")
    files = {entry["path"]: entry for entry in result["tree"]}
    require(result["truncated"] is False and len(files) == len(result["tree"]),
            "Incomplete repository tree.")
    return files


def blob(entry: dict) -> str:
    require(entry["mode"] == "100644" and entry["type"] == "blob", "Expected a plain file.")
    oid = sha(entry["sha"])
    record = repo(f"git/blobs/{oid}")
    require(record["sha"] == oid and record["encoding"] == "base64", "Unexpected blob metadata.")
    data = base64.b64decode(record["content"].replace("\n", ""), validate=True)
    # Git's blob ID is an integrity cross-check, not the package signature.
    digest = hashlib.sha1(f"blob {len(data)}\0".encode() + data, usedforsecurity=False)
    require(digest.hexdigest() == oid, "Blob does not match the selected tree.")
    return data.decode("ascii")


def pin_change(before: str, after: str) -> tuple[str, str, str]:
    for name in sorted(PACKAGES):
        pin = re.compile(rf"^({name}==)({VERSION})$", re.I | re.M)
        old, new = pin.findall(before), pin.findall(after)
        if len(old) == len(new) == 1 and old != new:
            label, source = old[0]
            target = new[0][1]
            left = tuple(map(int, source.split(".")))
            right = tuple(map(int, target.split(".")))
            require(left[0] == right[0] and right > left, "Not a stable same-major upgrade.")
            require(pin.sub(label + target, before) == after, "Unrelated direct requirement changes.")
            return name, source, target
    raise ManualReview("Expected one approved direct dependency upgrade.")


def lock_block(text: str, name: str, version: str) -> tuple[str, set[str]]:
    """Excise just the canonical pip-compile stanza; compare all other bytes exactly."""
    lines = text.split("\n")
    start = [i for i, line in enumerate(lines) if line.lower().startswith(name + "==")]
    require(len(start) == 1 and lines[start[0]] == f"{name}=={version} \\",
            "Missing, duplicate or inconsistent locked pin.")
    end = start[0]
    hashes = set()
    while lines[end].endswith(" \\"):
        end += 1
        match = re.fullmatch(r"    --hash=sha256:([0-9a-f]{64})(?: \\)?", lines[end])
        require(match and match[1] not in hashes, "Invalid or duplicate package hash.")
        hashes.add(match[1])
    return "\n".join(lines[:start[0]] + ["<package>"] + lines[end + 1:]), hashes


def check_files(base: str, head: str) -> tuple[str, str, str, set[str]]:
    # Comparing root tree entries also covers nested directories, mode changes,
    # renames and large diffs that GitHub might omit from a PR patch.
    old, new = root_files(base), root_files(head)
    changed = {path for path in old.keys() | new.keys() if old.get(path) != new.get(path)}
    require(changed == {PINS, LOCK} and old.keys() == new.keys(), "Unexpected PR file set.")
    name, source, target = pin_change(blob(old[PINS]), blob(new[PINS]))
    original, _ = lock_block(blob(old[LOCK]), name, source)
    proposed, hashes = lock_block(blob(new[LOCK]), name, target)
    require(original == proposed, "Unrelated lock changes.")
    return name, source, target, hashes


def check_provenance(base: str, head: str, name: str, target: str) -> None:
    commit = repo(f"commits/{head}")
    signed = commit["commit"]
    require(commit["sha"] == head and [p["sha"] for p in commit["parents"]] == [base]
            and commit["author"]["login"] == BOT and commit["committer"]["login"] == "web-flow"
            and signed["verification"]["verified"] is True and signed["verification"]["reason"] == "valid",
            "Expected one verified Dependabot commit on current main.")
    # Only accept the narrow machine-written trailer, never a PR label,
    # editable description, branch name or a release note mentioning security.
    message = signed["message"]
    marker = "\n---\nupdated-dependencies:\n"
    require(message.count(marker) == 1, "Ambiguous Dependabot metadata.")
    trailer = message.split(marker)[1]
    require(re.fullmatch(
        rf"- dependency-name: (?i:{name})\n"
        rf"(?:  dependency-version: {re.escape(target)}\n)?"
        r"  dependency-type: direct:production\n"
        r"  update-type: version-update:semver-(?:minor|patch)\n"
        rf"  dependency-group: security-{name}\n"
        r"\.\.\.\n+Signed-off-by: dependabot\[bot\] <support@github\.com>\n?", trailer),
        "No unambiguous security-only group in signed metadata.")


def advisories(name: str, version: str, kind: str) -> dict[str, dict]:
    """Get active advisories for an exact package version, refusing partial pages."""
    records = get(API, f"/advisories?type={kind}&ecosystem=pip&affects={name}%40{version}&per_page=100")
    require(isinstance(records, list) and len(records) < 100, "Incomplete advisory response.")
    active = {}
    for item in records:
        if item["withdrawn_at"] is not None:
            require(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", item["withdrawn_at"]),
                    "Malformed advisory withdrawal.")
            continue
        key = item["ghsa_id"]
        require(item["type"] == kind and re.fullmatch(r"GHSA-(?:[a-z0-9]{4}-){2}[a-z0-9]{4}", key)
                and key not in active, "Unexpected advisory identity.")
        active[key] = item
    return active


def first_fix(entry: dict, source: str, target: str) -> bool:
    # A version-filtered GHSA may still contain multiple disjoint ranges.
    # Accept only unambiguous comparisons of stable three-part versions.
    compare = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge, "=": operator.eq}
    bounds = entry["vulnerable_version_range"].split(",")
    require(1 <= len(bounds) <= 2, "Unsupported advisory range.")
    affected = []
    for bound in bounds:
        match = re.fullmatch(rf"(<=?|>=?|=)\s*({VERSION})", bound.strip())
        require(match, "Unsupported advisory version syntax.")
        affected.append((compare[match[1]], tuple(map(int, match[2].split(".")))))

    def contains(version: str) -> bool:
        parts = tuple(map(int, version.split(".")))
        return all(test(parts, boundary) for test, boundary in affected)

    require(contains(source) and not contains(target), "Advisory range conflicts with version lookups.")
    return entry["first_patched_version"] == target


def check_release(name: str, source: str, target: str, hashes: set[str]) -> list[str]:
    fixes = []
    for key, item in advisories(name, source, "reviewed").items():
        entries = [v for v in item["vulnerabilities"]
                   if v["package"]["ecosystem"] == "pip" and v["package"]["name"].lower() == name]
        require(len(entries) == 1, "Missing or ambiguous advisory range for this package.")
        if first_fix(entries[0], source, target):
            fixes.append(key)
    require(fixes, "No matching first patched release in the public advisory database.")
    for kind in ("reviewed", "unreviewed", "malware"):
        require(not advisories(name, target, kind), "Target still has an active advisory.")
    release = get("pypi.org", f"/pypi/{name}/{target}/json")
    info = release["info"]
    require(info["name"].lower() == name and info["version"] == target and info["yanked"] is False
            and release["vulnerabilities"] == [], "Release unavailable, yanked or flagged by PyPI.")
    files = release["urls"]
    require(isinstance(files, list) and files and all(f["yanked"] is False for f in files)
            and hashes == {f["digests"]["sha256"] for f in files},
            "The complete PyPI release hash set was not verified.")
    return sorted(fixes)


def current_pr(number: int, base: str, head: str, branch: str) -> str:
    pr = repo(f"pulls/{number}")
    require(pr["number"] == number and pr["state"] == "open" and pr["draft"] is False
            and pr["user"]["login"] == BOT and pr["user"]["type"] == "Bot"
            and pr["base"]["repo"]["full_name"] == pr["head"]["repo"]["full_name"] == REPO
            and pr["base"]["ref"] == "main" and pr["base"]["sha"] == base
            and pr["head"]["ref"] == branch and pr["head"]["sha"] == head
            and pr["commits"] == 1 and pr["changed_files"] == 2
            and pr["mergeable"] is True,
            "Not a current, mergeable, single-commit Dependabot PR.")
    return sha(pr["merge_commit_sha"])


def tested_checkout(run: dict, head: str) -> tuple[int, str]:
    # The run is associated with the head SHA; the runner tests the synthetic
    # merge. Jobs API step names bind this attempt to the checkout it tested.
    jobs = repo(f'actions/runs/{run["id"]}/attempts/{run["run_attempt"]}/jobs')
    require(jobs["total_count"] == len(jobs["jobs"]) == 1, "Missing or ambiguous verify job.")
    job = jobs["jobs"][0]
    steps = [step["name"] for step in job["steps"] if step["conclusion"] == "success"]
    checkout = [name for name in steps if name.startswith("Verify checkout ")]
    require(len(checkout) == 1, "Missing or ambiguous checkout evidence.")
    match = re.fullmatch(r"Verify checkout ([0-9a-f]{40}) for PR ([1-9][0-9]{0,9})", checkout[0])
    require(match, "Invalid checkout evidence.")
    required = ("Install hash-locked dependencies",
                "Verify lock, compilation and regressions", "Verify offline mirror and public safety",
                "Deterministic isolated render")
    require(job["name"] == "verify" and job["conclusion"] == "success" and job["head_sha"] == head
            and all(steps.count(step) == 1 for step in required),
            "Missing successful checks for the exact tested merge.")
    return int(match[2]), match[1]


def evaluate(run: dict, base: str) -> str:
    sha(base)
    require(run["event"] == "pull_request" and run["repository"]["full_name"] == REPO
            and run["head_repository"]["full_name"] == REPO and run["head_branch"].startswith("dependabot/pip/")
            and run["path"] == ".github/workflows/ci.yml" and run["status"] == "completed"
            and run["actor"]["login"] == BOT and run["conclusion"] == "success"
            and all(type(n) is int and n > 0 for n in (run["id"], run["run_attempt"])),
            "Not a successful same-repository PR run of read-only CI.")
    head, branch = sha(run["head_sha"]), run["head_branch"]
    number, merge = tested_checkout(run, head)
    # GitHub can return an empty association list. The CI step independently
    # binds both values; any supplied association must agree with it.
    links = run["pull_requests"]
    require(links == [] or (len(links) == 1 and links[0]["number"] == number
            and links[0]["head"]["sha"] == head and links[0]["base"]["sha"] == base),
            "CI was not linked to this revision.")
    require(current_pr(number, base, head, branch) == merge, "CI tested a different merge.")
    merge_commit = repo(f"git/commits/{merge}")
    require(merge_commit["sha"] == merge and [p["sha"] for p in merge_commit["parents"]] == [base, head],
            "Test merge does not combine this base and head.")
    name, source, target, hashes = check_files(base, head)
    check_provenance(base, head, name, target)
    fixes = check_release(name, source, target, hashes)

    # Re-read moving refs after the external lookups. A report is a point-in-time
    # observation, never a reusable authorisation to merge.
    latest = repo(f"actions/workflows/ci.yml/runs?event=pull_request&head_sha={head}&per_page=1")
    row = latest["workflow_runs"][0]
    require(all(row[key] == run[key] for key in ("id", "run_attempt", "head_sha", "status", "conclusion")),
            "A different CI run or attempt superseded this evidence.")
    require(current_pr(number, base, head, branch) == merge
            and repo("git/ref/heads/main")["object"]["sha"] == base,
            "The PR or main changed during evaluation.")
    return (f"Eligible in dry run only: PR #{number}, {name} {source} to {target}. "
            f"First-fix advisories: {', '.join(fixes)}.\n\nBase: {base}  \nHead: {head}  \nTest merge: {merge}  \n"
            f"CI: https://github.com/{REPO}/actions/runs/{run['id']}/attempts/{run['run_attempt']}")


def main() -> int:
    status = 0
    try:
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())
        result = evaluate(event["workflow_run"], os.environ["GITHUB_SHA"])
    except ManualReview as exc:
        result = f"Manual review: {exc}"
    except (KeyError, IndexError, TypeError, AttributeError, ValueError, OSError, http.client.HTTPException) as exc:
        # Do not echo remote text, exception messages or raw payloads into Actions.
        result = f"Manual review: incomplete evidence ({type(exc).__name__})."
        status = 1
    summary = f"## Security update dry run\n\n{result}\n\nNo approval, merge or deployment performed.\n"
    Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text(summary, encoding="utf-8")
    print(summary)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
