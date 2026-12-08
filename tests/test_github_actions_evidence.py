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
        return "/repos/example/project/actions/runs?head_sha=%s&per_page=100" % self.sha

    def jobs_path(self):
        return "/repos/example/project/actions/runs/123/jobs?per_page=100"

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
            if path.endswith("/124/jobs?per_page=100"):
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


if __name__ == "__main__":
    unittest.main()
