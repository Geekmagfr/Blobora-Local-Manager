"""Simulated API and gh output only; no network or credentials."""
import copy
import hashlib
import json
import pathlib
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import verify_checkout_lab as lab


class LabVerificationTests(unittest.TestCase):
    def setUp(self):
        self.run = {"id": lab.RUN, "run_attempt": lab.ATTEMPT, "head_sha": lab.SHA,
                    "event": "push", "head_branch": "main", "path": lab.WORKFLOW,
                    "status": "completed", "conclusion": "success",
                    "repository": {"id": lab.REPO_ID}, "head_repository": {"id": lab.REPO_ID}}
        self.job = {"id": lab.JOB, "run_id": lab.RUN, "run_attempt": lab.ATTEMPT,
                    "head_sha": lab.SHA, "name": "Checkout evidence lab",
                    "status": "completed", "conclusion": "success",
                    "started_at": "2026-12-09T15:19:15Z", "completed_at": "2026-12-09T15:19:33Z"}
        self.jobs = {"total_count": 1, "jobs": [self.job]}
        uri = f"https://github.com/{lab.REPO}/{lab.WORKFLOW}@{lab.REF}"
        self.cert = {"issuer": "https://token.actions.githubusercontent.com",
                     "subjectAlternativeName": uri, "buildSignerURI": uri,
                     "buildSignerDigest": lab.SHA, "buildConfigURI": uri,
                     "buildConfigDigest": lab.SHA, "runnerEnvironment": "github-hosted",
                     "sourceRepositoryURI": f"https://github.com/{lab.REPO}",
                     "sourceRepositoryIdentifier": str(lab.REPO_ID),
                     "sourceRepositoryDigest": lab.SHA, "sourceRepositoryRef": lab.REF,
                     "buildTrigger": "push",
                     "runInvocationURI": f"https://github.com/{lab.REPO}/actions/runs/{lab.RUN}/attempts/{lab.ATTEMPT}"}
        self.statement = {"predicateType": lab.TYPE, "predicate": lab.expected_report(),
                          "subject": [{"name": "report.json", "digest": {"sha256": lab.DIGEST}}]}
        self.entry = {"verificationResult": {"signature": {"certificate": self.cert},
                      "statement": self.statement, "verifiedTimestamps": [{"type": "mock"}]}}
        self.entries = [self.entry]

    def api(self, path):
        prefix = f"/repos/{lab.REPO}/actions/runs/{lab.RUN}/attempts/{lab.ATTEMPT}"
        if path == prefix:
            return self.run
        if path == prefix + "/jobs?per_page=100&page=1":
            return self.jobs
        self.fail("unexpected API path")

    def signatures(self, data):
        self.assertEqual(hashlib.sha256(data).hexdigest(), lab.DIGEST)
        return self.entries

    def result(self, verification=None):
        return lab.collect(self.api, verification or self.signatures)["checks"][0]

    def assert_rejected(self, verification=None):
        result = self.result(verification)
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["reason"], "sha_unverified")
        self.assertIsNone(result["evidence"])

    def test_exact_verified_control(self):
        result = self.result()
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["evidence"]["tested_sha"], lab.SHA)
        self.assertEqual(result["evidence"]["duration_seconds"], 18)
        self.assertEqual(result["evidence"]["sha_basis"], "verified_checkout")

    def test_all_certificate_claims_are_required(self):
        for key in list(self.cert):
            with self.subTest(key=key):
                previous = self.cert[key]
                self.cert[key] = "wrong"
                self.assert_rejected()
                self.cert[key] = previous

    def test_run_metadata_mismatch(self):
        for key in ("id", "run_attempt", "head_sha", "event", "head_branch", "path", "status", "conclusion"):
            with self.subTest(key=key):
                old = self.run[key]
                self.run[key] = None
                self.assert_rejected()
                self.run[key] = old

    def test_job_metadata_mismatch(self):
        for key in ("id", "run_id", "run_attempt", "head_sha", "name", "status", "conclusion"):
            with self.subTest(key=key):
                old = self.job[key]
                self.job[key] = None
                self.assert_rejected()
                self.job[key] = old

    def test_repository_identity(self):
        self.run["head_repository"]["id"] = 1
        self.assert_rejected()

    def test_duplicate_jobs(self):
        self.jobs["jobs"].append(copy.deepcopy(self.job))
        self.jobs["total_count"] = 2
        self.assert_rejected()

    def test_missing_total(self):
        del self.jobs["total_count"]
        self.assert_rejected()

    def test_bool_attempt(self):
        self.run["run_attempt"] = True
        self.assert_rejected()

    def test_tampered_predicate(self):
        self.statement["predicate"]["after_sha"] = "0" * 40
        self.assert_rejected()

    def test_wrong_subject_digest(self):
        self.statement["subject"][0]["digest"]["sha256"] = "0" * 64
        self.assert_rejected()

    def test_wrong_predicate_type(self):
        self.statement["predicateType"] = "other"
        self.assert_rejected()

    def test_missing_timestamp(self):
        self.entry["verificationResult"]["verifiedTimestamps"] = []
        self.assert_rejected()

    def test_duplicate_attestations(self):
        self.entries.append(copy.deepcopy(self.entry))
        self.assert_rejected()

    def test_empty_attestations(self):
        self.entries.clear()
        self.assert_rejected()

    def test_signature_failure(self):
        def fail(_data):
            raise lab.VerificationError("untrusted remote data")
        self.assert_rejected(fail)

    def test_api_unavailable(self):
        def fail(_path):
            raise lab.EvidenceError("private data")
        result = lab.collect(fail, self.signatures)
        self.assertNotIn("private data", json.dumps(result))
        self.assertEqual(result["checks"][0]["status"], "unknown")

    def test_gh_version_gate(self):
        for raw in (b"gh version 2.101.9", b"gh version 2.102.0-rc1", b"unexpected"):
            self.assertFalse(lab.gh_version_supported(raw))
        self.assertTrue(lab.gh_version_supported(b"gh version 2.106.0 (2026-11-25)"))

    def test_missing_gh(self):
        with patch.object(lab.shutil, "which", return_value=None):
            self.assert_rejected(lab.verify_signature)

    def test_gh_invocation_is_fixed_and_online(self):
        def gh(executable, cwd, *args):
            self.assertEqual(executable, "/usr/bin/gh")
            if args == ("--version",):
                return b"gh version 2.106.0 (2026-11-25)"
            self.assertEqual(args[:2], ("attestation", "verify"))
            self.assertEqual(pathlib.Path(args[2]).parent, pathlib.Path(cwd))
            self.assertEqual(hashlib.sha256(pathlib.Path(args[2]).read_bytes()).hexdigest(), lab.DIGEST)
            self.assertNotIn("--bundle", args)
            self.assertIn("--deny-self-hosted-runners", args)
            self.assertIn(lab.SHA, args)
            return json.dumps(self.entries).encode()
        with patch.object(lab.shutil, "which", return_value="/usr/bin/gh"), patch.object(lab, "run_gh", side_effect=gh):
            self.assertEqual(self.result(lab.verify_signature)["status"], "passed")


if __name__ == "__main__":
    unittest.main()
