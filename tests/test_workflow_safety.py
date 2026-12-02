import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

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

    def test_gate_outputs_noop_for_exact_deployment_and_retry_for_unproven_revision(self):
        gate = load("pages_deployment_gate_outputs", ROOT / "scripts/pages-deployment-gate.py")
        revision = "a" * 40
        exact = {"id": 3, "sha": revision, "created_at": "2026-01-01T00:00:00Z"}
        other = {**exact, "id": 4, "sha": "b" * 40}
        for deployments, statuses, needed, api_calls in (
            ([exact], [{"state": "success"}], "false", 2),
            ([exact], [{"state": "failure"}, {"state": "success"}], "true", 2),
            ([exact], [], "true", 2),
            ([exact, other], [], "true", 1),
            ([], [], "true", 1),
        ):
            with (
                self.subTest(deployments=deployments, statuses=statuses),
                patch.object(gate, "gh_json", side_effect=[deployments, statuses]) as api,
                patch.object(sys, "argv", ["gate", "--revision", revision, "--repository", "example/archive"]),
                redirect_stdout(StringIO()) as output,
            ):
                self.assertEqual(gate.main(), 0)
                self.assertEqual(output.getvalue(), f"needed={needed}\n")
                self.assertEqual(api.call_count, api_calls)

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
    observed = "b" * 40
    repository = "example/archive"
    main_ref = {"ref": "refs/heads/main", "object": {"type": "commit", "sha": revision}}
    newer_ref = {"ref": "refs/heads/main", "object": {"type": "commit", "sha": observed}}
    compare = {
        "status": "ahead", "ahead_by": 2, "behind_by": 0,
        "base_commit": {"sha": revision}, "merge_base_commit": {"sha": revision},
    }
    final_guard = "      - id: final\n"
    pages = PAGES_PATH.read_text(encoding="utf-8")

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.output = Path(temp.name) / "output"
        self.summary = Path(temp.name) / "summary"

    def run_inline_guard(self, *responses, revision=None, repository=None):
        self.output.unlink(missing_ok=True)
        self.summary.unlink(missing_ok=True)
        python = re.search(r"(?ms)^        run: &classify_revision \|\n(.*?)(?=^      - |\Z)", self.pages)[1]
        code = compile(textwrap.dedent(python), str(PAGES_PATH), "exec")
        with (
            patch.dict(os.environ, {
                "REVISION": self.revision if revision is None else revision,
                "GITHUB_REPOSITORY": self.repository if repository is None else repository,
                "GITHUB_OUTPUT": str(self.output),
                "GITHUB_STEP_SUMMARY": str(self.summary),
            }),
            patch.object(subprocess, "check_output", side_effect=[
                item if isinstance(item, (bytes, Exception)) else json.dumps(item).encode() for item in responses
            ]) as self.api,
        ):
            exec(code, {})

    def test_guard_accepts_only_matching_main_commit_from_repository_ref_endpoint(self):
        self.run_inline_guard(self.main_ref)
        self.api.assert_called_once_with(
            ["gh", "api", f"repos/{self.repository}/git/ref/heads/main"], timeout=30, stderr=subprocess.DEVNULL,
        )
        self.assertEqual(self.output.read_text(), "current=true\n")
        self.assertFalse(self.summary.exists())

    def test_guard_skips_only_confirmed_fast_forward_with_explicit_not_deployed_summary(self):
        self.run_inline_guard(self.newer_ref, self.compare)
        self.assertEqual(self.api.call_count, 2)
        self.api.assert_called_with(
            ["gh", "api", f"repos/{self.repository}/compare/{self.revision}...{self.observed}?per_page=1"],
            timeout=30, stderr=subprocess.DEVNULL,
        )
        self.assertEqual(self.output.read_text(), "current=false\n")
        self.assertEqual(
            self.summary.read_text(),
            f"Skipped: superseded by a newer main revision. Event `{self.revision}` not deployed; "
            f"observed main `{self.observed}` (confirmed fast-forward).\n",
        )

    def test_guard_rejects_wrong_ref_commit_sha_and_shape(self):
        for response in (
            {**self.main_ref, "ref": "refs/heads/main-old"},
            *({**self.main_ref, "object": {"type": "commit", "sha": sha}}
              for sha in (True, 123, "a" * 39, "A" * 40, self.revision + "\n", None)),
            {**self.main_ref, "object": {"type": "tag", "sha": self.revision}},
            {**self.main_ref, "object": {}},
            {**self.main_ref, "object": self.revision},
            {"object": self.main_ref["object"]},
            [self.main_ref],
            None,
        ):
            with self.subTest(response=response):
                self.assert_guard_failure("main", response)
                self.assertEqual(self.api.call_count, 1)

    def test_guard_rejects_rewind_divergence_and_unproven_or_malformed_comparisons(self):
        for response in (
            {**self.compare, "status": "behind", "ahead_by": 0, "behind_by": 2},
            {**self.compare, "status": "diverged", "behind_by": 2},
            {**self.compare, "status": "identical"},
            *({**self.compare, "ahead_by": value} for value in (True, 0, -1, "2", 2.0, None)),
            *({**self.compare, "behind_by": value} for value in (False, 1, "0", 0.0, None)),
            *({**self.compare, key: value} for key in ("base_commit", "merge_base_commit")
              for value in ({"sha": self.observed}, {}, self.revision, None)),
            {},
            [],
        ):
            with self.subTest(response=response):
                self.assert_guard_failure("comparison|confirmed fast-forward", self.newer_ref, response)
                self.assertEqual(self.api.call_count, 2)

    def assert_guard_failure(self, message, *responses, **kwargs):
        with self.assertRaisesRegex(SystemExit, message) as error:
            self.run_inline_guard(*responses, **kwargs)
        self.assertNotIn("untrusted payload", str(error.exception))
        self.assertFalse(self.output.exists())
        self.assertFalse(self.summary.exists())

    def test_guard_rejects_missing_or_malformed_data_and_api_failures(self):
        for response, message in (
            (b"", "response is malformed"),
            (b'{"field":', "response is malformed"),
            (b'{"field":{"sha":"first","sha":"second"}}', "response is malformed"),
            (b'{"field":NaN}', "response is malformed"),
            (subprocess.CalledProcessError(1, "gh", stderr=b"untrusted payload"), "gh exit status 1"),
            (subprocess.TimeoutExpired("gh", 30), "request timed out"),
            (OSError("untrusted payload"), "Could not run gh"),
        ):
            with self.subTest(response=response):
                self.assert_guard_failure(message, response)
                self.assert_guard_failure(message, self.newer_ref, response)
        self.assert_guard_failure("full event commit SHA", revision=self.revision[:7])
        self.api.assert_not_called()
        self.assert_guard_failure("GitHub owner/repository", repository="example/..")
        self.api.assert_not_called()

    def test_publication_wiring_for_skips_failures_noop_and_retry(self):
        # Evaluate only the conjunctions used by these steps, with mocked runner status and outputs.
        build, deploy = self.pages.split("\n  deploy:\n")
        deploy_if = re.search(r"(?m)^    if: >-\n((?:^      [^\n]+\n)+)", deploy)[1]

        def condition(job, step_header):
            step = job.split(f"      - {step_header}", 1)[1].split("\n      - ", 1)[0]
            return re.search(r"(?m)^        if: (.+)$", step)[1]

        def allowed(expression, values, *, success):
            if not success:  # Explicit or default Actions success check.
                return False
            for term in expression.split("&&"):
                if term.strip() != "success()":
                    key, expected = re.fullmatch(r"\s*([\w.]+) == '([\w]+)'\s*", term).groups()
                    if values.get(key) != expected:
                        return False
            return True

        checkout_if = condition(build, "uses: actions/checkout@")
        verify_if = condition(build, "name: Verify lock, compilation and regressions")
        post_build_if = condition(build, "id: post_build")
        upload_if = condition(build, "uses: actions/upload-pages-artifact@")
        action_if = condition(deploy, "id: deployment")
        # None models a skipped step (or a failing guard, if the job did not succeed).
        for label, initial, needed, build_success, post, final, deploy_success, expected in (
            ("already deployed", "true", "false", True, None, None, True, (True, False, False, False, False, False)),
            ("current retry", "true", "true", True, "true", "true", True, (True, True, True, True, True, True)),
            ("stale before checkout", "false", None, True, None, None, True, (False,) * 6),
            ("real verification failure", "true", "true", False, None, None, True, (True, True, False, False, False, False)),
            ("stale before upload", "true", "true", True, "false", None, True, (True, True, True, False, False, False)),
            ("artefact upload failed", "true", "true", False, "true", None, True, (True, True, True, True, False, False)),
            ("stale before deploy", "true", "true", True, "true", "false", True, (True, True, True, True, True, False)),
            ("final guard failed", "true", "true", True, "true", None, False, (True, True, True, True, True, False)),
        ):
            with self.subTest(scenario=label):
                values = {
                    "steps.initial.outputs.current": initial,
                    "steps.gate.outputs.needed": needed,
                    "steps.post_build.outputs.current": post,
                    "steps.final.outputs.current": final,
                    "needs.build.result": "success" if build_success else "failure",
                    "needs.build.outputs.needed": needed,
                    "needs.build.outputs.current": post,
                }
                self.assertEqual((
                    allowed(checkout_if, values, success=True),
                    allowed(verify_if, values, success=True),
                    allowed(post_build_if, values, success=build_success or post is not None),
                    allowed(upload_if, values, success=build_success or post is not None),
                    allowed(deploy_if, values, success=True),
                    allowed(action_if, values, success=deploy_success),
                ), expected)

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
                (self.pages.replace(self.final_guard, "      - uses: actions/checkout@v7\n" + self.final_guard),
                 "must not check out"),
                (self.pages.replace("REVISION: ${{ github.sha }}", "REVISION: ${{ github.event.workflow_run.head_sha }}"),
                 "guard missing REVISION"),
                (self.pages.replace(self.final_guard, self.final_guard + "        continue-on-error: true\n"),
                 "must not suppress or bypass failures"),
                (self.pages.replace("run: *classify_revision", "run: echo current=true", 1),
                 "post_build revision guard missing"),
                (self.pages.replace("success() && steps.initial.outputs.current == 'true'", "success()", 1),
                 "checkout has an incorrect success condition"),
                (self.pages.replace("make verify-offline PYTHON=python", "# removed"),
                 "verify-offline verification must precede"),
                (self.pages.replace(" && steps.post_build.outputs.current == 'true'", ""),
                 "artefact upload has an incorrect success condition"),
                (self.pages.replace("steps.post_build.outputs.current }}", "steps.initial.outputs.current }}"),
                 "must expose the retry gate and post-build revision outputs"),
                (self.pages.replace("needs.build.result == 'success' &&", "always() &&"),
                 "deploy must require a successful, needed and current build"),
                (self.pages.replace("success() && steps.final.outputs.current == 'true'", "success()"),
                 "deployment action has an incorrect success condition"),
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
