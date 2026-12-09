#!/usr/bin/env python3
"""Tests unitaires de la collecte GitHub Actions (HTTP simulé, aucun réseau)."""
import importlib.util
import os
import unittest

SCRIPT = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "tools", "github_actions_evidence.py"
)
SPEC = importlib.util.spec_from_file_location("github_actions_evidence", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class EvidenceCollectorTests(unittest.TestCase):
    def setUp(self):
        self.sha = "a" * 40
        self.catalog = {
            "checks": [{
                "id": "unit-tests",
                "name": "Unit tests",
                "execution": {
                    "mode": "github_actions",
                    "workflow_file": ".github/workflows/ci.yml",
                    "job_name": "Unit tests",
                },
            }]
        }
        self.run = {
            "id": 123,
            "head_sha": self.sha,
            "path": ".github/workflows/ci.yml@refs/heads/main",
            "status": "completed",
            "conclusion": "success",
            "created_at": "2026-12-08T10:00:00Z",
            "run_attempt": 1,
            "html_url": "https://github.com/example/project/actions/runs/123",
        }

    def collector(self, payloads):
        calls = []

        def fake(path):
            calls.append(path)
            if path not in payloads:
                raise AssertionError("Unexpected API route: " + path)
            return payloads[path]

        result = MODULE.collect_catalog_evidence(
            "example/project", self.sha, self.catalog, get_json=fake
        )
        return result, calls

    def runs_path(self):
        return "/repos/example/project/actions/runs?head_sha=%s&per_page=100&page=1" % self.sha

    def jobs_path(self):
        return "/repos/example/project/actions/runs/123/jobs?per_page=100&page=1"

    def test_success_requires_exact_sha_workflow_and_job(self):
        wrong_sha = dict(self.run, head_sha="b" * 40)
        result, calls = self.collector({
            self.runs_path(): {"workflow_runs": [wrong_sha, self.run]},
            self.jobs_path(): {"jobs": [{
                "name": "Unit tests", "status": "completed", "conclusion": "success"
            }]},
        })
        self.assertEqual("passed", result["unit-tests"]["status"])
        self.assertEqual(2, len(calls))
        self.assertIn(self.sha, calls[0])

    def test_failure_is_reported(self):
        result, unused = self.collector({
            self.runs_path(): {"workflow_runs": [self.run]},
            self.jobs_path(): {"jobs": [{
                "name": "Unit tests", "status": "completed", "conclusion": "failure"
            }]},
        })
        self.assertEqual("failed", result["unit-tests"]["status"])

    def test_skipped_is_not_passed(self):
        result, unused = self.collector({
            self.runs_path(): {"workflow_runs": [self.run]},
            self.jobs_path(): {"jobs": [{
                "name": "Unit tests", "status": "completed", "conclusion": "skipped"
            }]},
        })
        self.assertEqual("skipped", result["unit-tests"]["status"])

    def test_neutral_conclusion_is_unknown_not_passed(self):
        result, unused = self.collector({
            self.runs_path(): {"workflow_runs": [self.run]},
            self.jobs_path(): {"jobs": [{
                "name": "Unit tests", "status": "completed", "conclusion": "neutral"
            }]},
        })
        self.assertEqual("unknown", result["unit-tests"]["status"])

    def test_running_job_is_pending(self):
        result, unused = self.collector({
            self.runs_path(): {"workflow_runs": [self.run]},
            self.jobs_path(): {"jobs": [{
                "name": "Unit tests", "status": "in_progress", "conclusion": None
            }]},
        })
        self.assertEqual("pending", result["unit-tests"]["status"])

    def test_running_workflow_does_not_claim_success(self):
        run = dict(self.run, status="in_progress")
        result, calls = self.collector({self.runs_path(): {"workflow_runs": [run]}})
        self.assertEqual("pending", result["unit-tests"]["status"])
        self.assertEqual(1, len(calls))

    def test_missing_run_is_not_collected(self):
        result, calls = self.collector({self.runs_path(): {"workflow_runs": []}})
        self.assertEqual("not_collected", result["unit-tests"]["status"])
        self.assertEqual(1, len(calls))

    def test_job_name_must_match_exactly(self):
        result, unused = self.collector({
            self.runs_path(): {"workflow_runs": [self.run]},
            self.jobs_path(): {"jobs": [{
                "name": "Unit tests (ubuntu-latest)", "status": "completed",
                "conclusion": "success"
            }]},
        })
        self.assertEqual("not_collected", result["unit-tests"]["status"])

    def test_latest_run_is_selected(self):
        older = dict(self.run, id=122, created_at="2026-12-07T10:00:00Z")
        latest = dict(self.run, id=124, created_at="2026-12-08T11:00:00Z")
        calls = []

        def fake(path):
            calls.append(path)
            if path == self.runs_path():
                return {"workflow_runs": [latest, older]}
            if path.endswith("/124/jobs?per_page=100&page=1"):
                return {"jobs": [{"name": "Unit tests", "status": "completed", "conclusion": "success"}]}
            raise AssertionError("Older run must not be queried")

        result = MODULE.collect_catalog_evidence("example/project", self.sha, self.catalog, get_json=fake)
        self.assertEqual("passed", result["unit-tests"]["status"])
        self.assertTrue(any("/124/jobs" in path for path in calls))
        self.assertFalse(any("/122/jobs" in path for path in calls))

    def test_api_failure_never_claims_success(self):
        def fail(path):
            raise MODULE.EvidenceError("API inaccessible")
        result = MODULE.collect_catalog_evidence("example/project", self.sha, self.catalog, get_json=fail)
        self.assertEqual("not_collected", result["unit-tests"]["status"])

    def test_manual_only_catalog_makes_no_api_call(self):
        catalog = {"checks": [{
            "id": "hardware", "execution": {"mode": "manual"}
        }]}
        result = MODULE.collect_catalog_evidence("example/project", self.sha, catalog)
        self.assertEqual({}, result)

    def test_repository_slug_supports_https_and_ssh(self):
        self.assertEqual("owner/repo", MODULE.parse_repository_slug("https://github.com/owner/repo.git"))
        self.assertEqual("owner/repo", MODULE.parse_repository_slug("git@github.com:owner/repo.git"))
        with self.assertRaises(MODULE.EvidenceError):
            MODULE.parse_repository_slug("https://example.com/owner/repo.git")
        self.assertEqual(".github/workflows/ci.yml", MODULE.workflow_path(self.run))

    def test_runs_are_paginated_until_a_short_page(self):
        first_page = [dict(self.run, id=1000 + index, head_sha="b" * 40) for index in range(100)]
        second_page = [dict(self.run, id=2000 + index, head_sha="b" * 40) for index in range(99)]
        second_page.append(self.run)
        calls = []

        def fake(path):
            calls.append(path)
            if "/jobs?" in path:
                return {"jobs": [{"name": "Unit tests", "status": "completed", "conclusion": "success"}]}
            if path.endswith("page=1"):
                return {"workflow_runs": first_page}
            if path.endswith("page=2"):
                return {"workflow_runs": second_page}
            if path.endswith("page=3"):
                return {"workflow_runs": []}
            raise AssertionError("Unexpected API route: " + path)

        result = MODULE.collect_catalog_evidence("example/project", self.sha, self.catalog, get_json=fake)
        self.assertEqual("passed", result["unit-tests"]["status"])
        self.assertEqual(4, len(calls))
        self.assertTrue(any("page=2" in path for path in calls))
        self.assertTrue(any("page=3" in path for path in calls))

    def test_jobs_are_paginated_before_matching(self):
        unrelated = [{"name": "Other job %d" % index, "status": "completed", "conclusion": "success"} for index in range(100)]
        calls = []

        def fake(path):
            calls.append(path)
            if path == self.runs_path():
                return {"workflow_runs": [self.run]}
            if path.endswith("page=1"):
                return {"jobs": unrelated}
            if path.endswith("page=2"):
                return {"jobs": [{"name": "Unit tests", "status": "completed", "conclusion": "success"}]}
            raise AssertionError("Unexpected API route: " + path)

        result = MODULE.collect_catalog_evidence("example/project", self.sha, self.catalog, get_json=fake)
        self.assertEqual("passed", result["unit-tests"]["status"])
        self.assertEqual(3, len(calls))

    def test_page_limit_never_reports_missing_proof_as_success(self):
        def fake(path):
            if "/actions/runs?" in path:
                return {"workflow_runs": [{"id": index, "head_sha": self.sha, "path": ".github/workflows/ci.yml"} for index in range(100)]}
            raise AssertionError("Jobs must not be queried after a truncated page sequence")

        original_limit = MODULE.API_MAX_PAGES
        MODULE.API_MAX_PAGES = 2
        try:
            result = MODULE.collect_catalog_evidence("example/project", self.sha, self.catalog, get_json=fake)
        finally:
            MODULE.API_MAX_PAGES = original_limit
        self.assertEqual("not_collected", result["unit-tests"]["status"])
        self.assertIn("tronquée", result["unit-tests"]["detail"])


class CompactEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.sha = "a" * 40
        self.catalog = {"checks": [
            {"id": "test", "execution": {"mode": "github_actions",
             "workflow_file": ".github/workflows/ci.yml", "job_name": "Test"}},
            {"id": "hardware", "execution": {"mode": "manual"}},
        ]}
        self.run = {"id": 123, "run_attempt": 2, "head_sha": self.sha,
                    "path": ".github/workflows/ci.yml@refs/heads/main",
                    "event": "pull_request", "status": "completed",
                    "created_at": "2026-12-09T10:00:00Z",
                    "html_url": "https://evil.invalid/secret"}
        self.job = {"id": 456, "name": "Test", "status": "completed",
                    "conclusion": "success", "run_id": 123, "run_attempt": 2,
                    "head_sha": self.sha, "started_at": "2026-12-09T10:01:00Z",
                    "completed_at": "2026-12-09T10:02:20Z",
                    "logs": "SECRET", "tested_sha": self.sha}

    def report(self, runs=None, jobs=None):
        def fake(path):
            if "/attempts/2/jobs?" in path:
                return {"jobs": [self.job] if jobs is None else jobs}
            if "/actions/runs?head_sha=" in path:
                return {"workflow_runs": [self.run] if runs is None else runs}
            raise AssertionError(path)
        return MODULE.collect_compact_evidence(
            "example/project", self.sha, self.catalog, get_json=fake)

    def test_completed_never_attests_checkout(self):
        import json
        for conclusion in ("success", "failure", "cancelled", "skipped", "neutral"):
            self.job["conclusion"] = conclusion
            report = self.report()
            check = report["checks"][0]
            self.assertEqual(("unknown", "sha_unverified"), (check["status"], check["reason"]))
            self.assertEqual(80, check["evidence"]["duration_seconds"])
            self.assertIsNone(check["evidence"]["tested_sha"])
            self.assertEqual(2, check["evidence"]["run_attempt"])
            self.assertNotIn("SECRET", json.dumps(report))
            self.assertNotIn("evil.invalid", json.dumps(report))
            self.assertEqual("manual_required", report["checks"][1]["status"])

    def test_pending(self):
        self.run["status"] = "queued"
        self.assertEqual("pending", self.report()["checks"][0]["status"])

    def test_absence(self):
        self.assertEqual("no_run", self.report(runs=[])["checks"][0]["reason"])
        self.assertEqual("no_job", self.report(jobs=[])["checks"][0]["reason"])
        self.assertEqual("no_run", self.report(runs=[dict(self.run, head_sha="b"*40)])["checks"][0]["reason"])

    def test_duplicate_jobs_and_runs(self):
        self.assertEqual("ambiguous", self.report(jobs=[self.job, self.job])["checks"][0]["reason"])
        self.assertEqual("ambiguous", self.report(runs=[self.run, dict(self.run, id=124)])["checks"][0]["reason"])

    def test_rerun_and_mismatches(self):
        older = dict(self.run, run_attempt=1)
        self.assertEqual(2, self.report(runs=[older, self.run])["checks"][0]["evidence"]["run_attempt"])
        for field, value in (("run_attempt", 1), ("run_id", 9), ("head_sha", "b"*40), ("id", True)):
            self.assertEqual("invalid_response", self.report(jobs=[dict(self.job, **{field:value})])["checks"][0]["reason"])

    def test_invalid_inputs(self):
        for repo, sha in (("../project", self.sha), ("example/project", "bad")):
            with self.assertRaises(MODULE.EvidenceError):
                MODULE.collect_compact_evidence(repo, sha, self.catalog)
        self.catalog["checks"].append(self.catalog["checks"][0])
        with self.assertRaises(MODULE.EvidenceError):
            MODULE.collect_compact_evidence("example/project", self.sha, self.catalog)

    def test_truncated_data_and_api_error(self):
        for get_json in (lambda path: {"workflow_runs": [], "total_count": 1},
                         lambda path: {"workflow_runs": [self.run]*100}):
            report = MODULE.collect_compact_evidence(
                "example/project", self.sha, self.catalog, get_json=get_json)
            self.assertEqual("api_unavailable", report["checks"][0]["reason"])
        def fail(path):
            raise MODULE.EvidenceError("SECRET")
        report = MODULE.collect_compact_evidence("example/project", self.sha, self.catalog, get_json=fail)
        self.assertEqual("api_unavailable", report["checks"][0]["reason"])
        self.assertNotIn("SECRET", str(report))

    def test_manual_no_network(self):
        self.catalog["checks"].pop(0)
        def fail(path):
            raise AssertionError(path)
        self.assertEqual("manual_required", MODULE.collect_compact_evidence(
            "example/project", self.sha, self.catalog, get_json=fail)["checks"][0]["status"])

    def test_redirect_rejected_before_following(self):
        request = MODULE.urllib.request.Request("https://api.github.com/repos/example/project",
                                               headers={"Authorization": "Bearer SECRET"})
        with self.assertRaises(MODULE.EvidenceError) as raised:
            MODULE.NoRedirect().redirect_request(request, None, 302, "", {}, "https://evil.invalid")
        self.assertNotIn("SECRET", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
