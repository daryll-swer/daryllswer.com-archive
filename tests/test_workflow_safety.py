import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import textwrap
from unittest.mock import patch
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CHECKER = load("workflow_change_checker", ROOT / "scripts/check-workflow-changes.py")
DETECTOR = load("workflow_safety_detector", ROOT / "scripts/check-canonical-drift.py")
VALIDATOR = load("workflow_safety_validator", ROOT / "scripts/validate-mirror.py")
PAGES_PATH = ROOT / ".github/workflows/deploy-pages.yml"


class WorkflowSafetyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.old_roots = CHECKER.ROOT, DETECTOR.ROOT
        CHECKER.ROOT = DETECTOR.ROOT = self.root
        (self.root / "content/posts/2026-01-01-retired").mkdir(parents=True)
        (self.root / "content/posts/2026-01-01-retired/index.md").write_text("retired", encoding="utf-8")
        self.manifest = {
            "post_count": 1,
            "generated_at": "2026-01-01T00:00:00Z",
            "posts": [{"id": 7, "slug": "retired", "canonical_url": "https://example.com/retired/", "bundle_path": "content/posts/2026-01-01-retired"}],
        }
        self.registry = {"7": {"rights_holder": "Owner"}, "8": {"rights_holder": "Other"}}
        (self.root / "archive-manifest.json").write_text(json.dumps(self.manifest), encoding="utf-8")
        (self.root / "content/rights-registry.json").write_text(json.dumps(self.registry), encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=self.root, check=True)
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)
        subprocess.run(["git", "commit", "-qm", "base"], cwd=self.root, check=True)

    def tearDown(self):
        CHECKER.ROOT, DETECTOR.ROOT = self.old_roots
        self.temp.cleanup()

    def action_plan(self, path):
        evidence = {
            "passed": True,
            "rest": {"passed": True, "status": 404},
            "canonical_route": {"passed": True, "status": 410},
        }
        drift = {
            "missing_posts": [{"id": 7, "slug": "retired", "canonical_url": "https://example.com/retired/", "bundle_path": "content/posts/2026-01-01-retired"}],
            "archived_post_count": 1,
            "live_post_count": 0,
            "new_ids": [], "relocated_posts": [], "changed_posts": [],
        }
        status = {"state": "healthy", "frozen": False, "retirement_candidates": [{
            "id": 7, "slug": "retired", "canonical_url": "https://example.com/retired/", "bundle_path": "content/posts/2026-01-01-retired",
            "healthy_confirmations": [
                {"observed_at": "2026-01-01T00:00:00+00:00"},
                {"observed_at": "2026-01-09T00:00:00+00:00"},
            ],
        }]}
        plan = DETECTOR.build_action_plan(
            status, drift, "2026-01-10T00:00:00+00:00", evidence,
            media_audit={"status": "complete", "distinct_urls": 0, "checked_urls": 0, "changed_assets": 0, "bytes_checked": 0, "failures": [], "elapsed_seconds": 0},
        )
        self.assertTrue(plan["retirement"]["eligible"])
        path.write_text(json.dumps(plan), encoding="utf-8")
        return plan

    def test_registry_allowlist_permits_exact_plan_retirement_only(self):
        plan_path = Path(self.temp.name).parent / (Path(self.temp.name).name + "-plan.json")
        try:
            plan = self.action_plan(plan_path)
            updated = dict(self.registry)
            del updated["7"]
            (self.root / "content/rights-registry.json").write_text(json.dumps(updated), encoding="utf-8")
            self.manifest["posts"] = []
            self.manifest["post_count"] = 0
            (self.root / "archive-manifest.json").write_text(json.dumps(self.manifest), encoding="utf-8")
            import shutil
            shutil.rmtree(self.root / plan["retirement"]["candidate"]["bundle_path"])
            base = CHECKER.registry_bytes("HEAD:content/rights-registry.json")
            self.assertEqual(CHECKER.expected_registry(base, plan_path), CHECKER.json_bytes(updated))

            unrelated = {**updated, "8": {"rights_holder": "Edited"}}
            (self.root / "content/rights-registry.json").write_text(json.dumps(unrelated), encoding="utf-8")
            self.assertNotEqual(CHECKER.expected_registry(base, plan_path), CHECKER.content("content/rights-registry.json", False))
        finally:
            plan_path.unlink(missing_ok=True)

    def test_staged_retirement_rejects_bundle_entry_left_in_index(self):
        plan_path = Path(self.temp.name).parent / (Path(self.temp.name).name + "-staged-plan.json")
        try:
            plan = self.action_plan(plan_path)
            updated = dict(self.registry)
            del updated["7"]
            (self.root / "content/rights-registry.json").write_text(json.dumps(updated), encoding="utf-8")
            self.manifest["posts"] = []
            self.manifest["post_count"] = 0
            (self.root / "archive-manifest.json").write_text(json.dumps(self.manifest), encoding="utf-8")
            import shutil
            shutil.rmtree(self.root / plan["retirement"]["candidate"]["bundle_path"])
            subprocess.run(["git", "add", "-A"], cwd=self.root, check=True)
            bundle = self.root / plan["retirement"]["candidate"]["bundle_path"]
            bundle.mkdir(parents=True)
            (bundle / "stale.md").write_text("stale staged content", encoding="utf-8")
            subprocess.run(["git", "add", str(bundle / "stale.md")], cwd=self.root, check=True)
            base = CHECKER.registry_bytes("HEAD:content/rights-registry.json")
            with self.assertRaisesRegex(ValueError, "remains in the staged index"):
                CHECKER.expected_registry(base, plan_path, staged=True)
        finally:
            plan_path.unlink(missing_ok=True)

    def test_retirement_requires_action_and_version_not_only_eligible_boolean(self):
        plan_path = Path(self.temp.name).parent / (Path(self.temp.name).name + "-invalid-plan.json")
        try:
            plan = self.action_plan(plan_path)
            plan["action"] = "none"
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            base = CHECKER.registry_bytes("HEAD:content/rights-registry.json")
            self.assertEqual(CHECKER.expected_registry(base, plan_path), base)
        finally:
            plan_path.unlink(missing_ok=True)

    def test_pages_workflow_skips_only_successful_revision_and_retries_missing_record(self):
        text = (ROOT / ".github/workflows/deploy-pages.yml").read_text(encoding="utf-8")
        self.assertIn("scripts/pages-deployment-gate.py", text)
        self.assertIn("if: needs.build.outputs.needed == 'true'", text)
        self.assertIn("cancel-in-progress: false", text)
        self.assertIn("Recheck current main immediately before deployment", text)

    def test_canonical_completion_deploys_trusted_main_sha_without_reusable_call(self):
        pages = (ROOT / ".github/workflows/deploy-pages.yml").read_text(encoding="utf-8")
        canonical = (ROOT / ".github/workflows/canonical-drift.yml").read_text(encoding="utf-8")
        self.assertIn('workflows: ["Canonical drift check"]', pages)
        self.assertIn("types: [completed]", pages)
        self.assertIn("branches: [main]", pages)
        self.assertIn("workflow_run.conclusion == 'success'", pages)
        self.assertIn("workflow_run.head_branch == 'main'", pages)
        self.assertIn("workflow_run.head_repository.full_name == github.repository", pages)
        self.assertEqual(pages.count("ref: ${{ github.sha }}"), 1)
        self.assertNotIn("actions/checkout@", pages.partition("\n  deploy:\n")[2])
        self.assertIn("REVISION: ${{ github.sha }}", pages.partition("\n  deploy:\n")[2])
        self.assertNotIn("workflow_call:", pages)
        self.assertNotIn("inputs.revision", pages)
        self.assertNotIn("uses: ./.github/workflows/deploy-pages.yml", canonical)

    def test_gate_uses_only_latest_deployment_status_for_sha(self):
        gate = load("pages_deployment_gate_test", ROOT / "scripts/pages-deployment-gate.py")
        records = [
            {"id": 1, "sha": "abc", "created_at": "2026-01-01T00:00:00Z"},
            {"id": 2, "sha": "def", "created_at": "2026-01-02T00:00:00Z"},
        ]
        statuses = {1: [{"state": "success"}], 2: [{"state": "inactive"}, {"state": "success"}]}
        fetch = lambda deployment_id: statuses[deployment_id]
        self.assertFalse(gate.latest_status_for_revision("abc", records, fetch))
        self.assertFalse(gate.latest_status_for_revision("def", records, fetch))
        statuses[2] = [{"state": "success"}]
        self.assertTrue(gate.latest_status_for_revision("def", records, fetch))
        statuses[2] = [{"state": "failure"}]
        self.assertFalse(gate.latest_status_for_revision("def", records, fetch))

    def test_deployment_api_error_fails_closed(self):
        gate = load("pages_deployment_gate_api_error", ROOT / "scripts/pages-deployment-gate.py")
        with patch.object(gate.subprocess, "check_output", side_effect=subprocess.CalledProcessError(1, "gh")):
            with self.assertRaises(subprocess.CalledProcessError):
                gate.gh_json("repos/example/repo/deployments")

    def test_gate_api_queries_are_bounded_to_latest_deployment_and_status(self):
        gate = load("pages_deployment_gate_bounded_calls", ROOT / "scripts/pages-deployment-gate.py")
        calls = []

        def capture(argv, **_kwargs):
            calls.append(argv)
            return "[]"

        with patch.object(gate.subprocess, "check_output", side_effect=capture):
            gate.gh_json("repos/example/repo/deployments?environment=github-pages&per_page=100")
            gate.gh_json("repos/example/repo/deployments/3/statuses?per_page=1")
        self.assertEqual(len(calls), 2)
        self.assertTrue(all("--paginate" not in call for call in calls))
        self.assertIn("per_page=100", calls[0][-1])
        self.assertIn("per_page=1", calls[1][-1])


class PagesVerificationTests(unittest.TestCase):
    revision = "a" * 40
    repository = "example/archive"
    main_ref = {"ref": "refs/heads/main", "object": {"type": "commit", "sha": revision}}
    guard_name = "      - name: Recheck current main immediately before deployment\n"
    pages = PAGES_PATH.read_text(encoding="utf-8")

    def run_inline_guard(self, response: bytes | Exception, *, revision: str | None = None):
        step = self.pages.split(self.guard_name, 1)[1]
        python = re.search(r"(?ms)^        run: \|\n(.*?)(?=^      - |\Z)", step)[1]
        code = compile(textwrap.dedent(python), str(PAGES_PATH), "exec")
        with (
            patch.dict(os.environ, {"REVISION": self.revision if revision is None else revision,
                                    "GITHUB_REPOSITORY": self.repository}),
            patch.object(subprocess, "check_output",
                         return_value=response if isinstance(response, bytes) else None,
                         side_effect=response if isinstance(response, Exception) else None) as api,
        ):
            exec(code, {})
        return api

    def test_guard_accepts_only_matching_main_commit_from_repository_ref_endpoint(self):
        api = self.run_inline_guard(json.dumps(self.main_ref).encode())
        api.assert_called_once_with(["gh", "api", f"repos/{self.repository}/git/ref/heads/main"], timeout=30)

    def test_guard_rejects_wrong_ref_commit_sha_and_shape(self):
        for response in (
            {**self.main_ref, "ref": "refs/heads/main-old"},
            {**self.main_ref, "object": {**self.main_ref["object"], "sha": "b" * 40}},
            {**self.main_ref, "object": {**self.main_ref["object"], "type": "tag"}},
            {**self.main_ref, "object": {}},
            {**self.main_ref, "object": self.revision},
            {"object": self.main_ref["object"]},
            [self.main_ref],
            None,
        ):
            with self.subTest(response=response), self.assertRaises(SystemExit):
                self.run_inline_guard(json.dumps(response).encode())

    def test_guard_rejects_missing_or_malformed_data_and_api_failures(self):
        for response, error in (
            (b"", json.JSONDecodeError),
            (b'{"ref":', json.JSONDecodeError),
            (b'{"ref":"head","ref":"refs/heads/main"}', ValueError),
            (subprocess.CalledProcessError(1, "gh", output=json.dumps(self.main_ref).encode()),
             subprocess.CalledProcessError),
            (subprocess.TimeoutExpired("gh", 30), subprocess.TimeoutExpired),
        ):
            with self.subTest(response=response), self.assertRaises(error):
                self.run_inline_guard(response)
        with self.assertRaisesRegex(SystemExit, "full event commit SHA"):
            self.run_inline_guard(json.dumps(self.main_ref).encode(), revision=self.revision[:7])

    def test_validator_rejects_checkout_guard_override_and_suppressed_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / ".github/workflows/deploy-pages.yml"
            path.parent.mkdir(parents=True)

            def validate(workflow):
                path.write_text(workflow, encoding="utf-8")
                errors = []
                with patch.object(VALIDATOR, "ROOT", root):
                    VALIDATOR.validate_pages_deployment_workflow(errors)
                return errors

            self.assertEqual(validate(self.pages), [])
            for workflow, message in (
                (self.pages.replace(self.guard_name, "      - uses: actions/checkout@v7\n" + self.guard_name),
                 "must not check out"),
                (self.pages.replace("REVISION: ${{ github.sha }}", "REVISION: ${{ github.event.workflow_run.head_sha }}"),
                 "guard missing REVISION"),
                (self.pages.replace(self.guard_name, self.guard_name + "        continue-on-error: true\n"),
                 "must run and fail closed"),
            ):
                with self.subTest(message=message):
                    self.assertTrue(any(message in error for error in validate(workflow)))

    def test_workflows_share_all_verification_and_pages_retains_whole_tree_diff(self):
        ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        for target in ("verify-regressions", "verify-offline", "verify-generated"):
            self.assertIn(f"make {target} PYTHON=python", ci)
            self.assertIn(f"make {target} PYTHON=python", self.pages)
        self.assertRegex(self.pages, r"make verify-offline PYTHON=python\n          git diff --exit-code HEAD\n")

    def test_shared_generated_check_rejects_tracked_and_untracked_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "Makefile").write_bytes((ROOT / "Makefile").read_bytes())
            (root / ".gitignore").write_text("docs/VALIDATION.local.md\n", encoding="utf-8")
            for directory in ("docs", "data"):
                (root / directory).mkdir()
            output = root / "docs/index.html"
            output.write_text("tracked", encoding="utf-8")

            def git(*args):
                subprocess.run(["git", *args], cwd=root, check=True)

            def verify():
                return subprocess.run(["make", "verify-generated", "PYTHON=true"], cwd=root,
                                      capture_output=True, text=True)

            git("init", "-q")
            git("add", ".")
            git("-c", "user.email=test@example.com", "-c", "user.name=Test", "commit", "-qm", "base")
            self.assertEqual(verify().returncode, 0)
            for path in ("docs/VALIDATION.local.md", "data/new file.json"):
                with self.subTest(path=path):
                    extra = root / path
                    extra.write_text("untracked", encoding="utf-8")
                    result = verify()
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(path, result.stderr)
                    extra.unlink()
            output.write_text("changed", encoding="utf-8")
            self.assertNotEqual(verify().returncode, 0)
            git("add", "docs/index.html")
            self.assertNotEqual(verify().returncode, 0)


if __name__ == "__main__":
    unittest.main()
