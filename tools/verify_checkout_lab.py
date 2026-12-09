#!/usr/bin/env python3
"""Opt-in pilot: independently verify one explicitly approved lab run.

No catalog, remote project commands, signing, or automatic installation.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

from github_actions_evidence import api_get_json, EvidenceError, _duration

REPO = "Geekmagfr/test-cicd"
SHA = "124ff679f5cf513086b1f167b98dffcfcac3d14c"
RUN = 48334777365
ATTEMPT = 1
JOB = 148412669689
REPO_ID = 1489013696
WORKFLOW = ".github/workflows/checkout-evidence.yml"
REF = "refs/heads/main"
TYPE = f"https://github.com/{REPO}/blobora-checkout-lab/v1"
DIGEST = "29213e8f90c35905e9116185339c0b7d52254f85514532e948efe944cb0d503a"

MIN_GH = (2, 102, 0)
CHECK_ID = "lab.git-commit-type"

class VerificationError(Exception):
    pass

def require(condition, label):
    if not condition:
        raise VerificationError(label)

def run_gh(executable, cwd, *args):
    # Trusted local executable only, no shell, no remote-derived command args.
    env = os.environ.copy()
    for key in ("GH_DEBUG", "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN"):
        env.pop(key, None)
    env.update(GH_HOST="github.com", GH_PROMPT_DISABLED="1", GH_PAGER="cat",
               GH_NO_UPDATE_NOTIFIER="1", GH_NO_EXTENSION_UPDATE_NOTIFIER="1")
    with tempfile.TemporaryFile() as output:
        result = subprocess.run([executable, *args], cwd=cwd, env=env,
                                stdout=output, stderr=subprocess.DEVNULL,
                                timeout=60, check=False)
        require(result.returncode == 0, "gh command")
        require(output.tell() <= 2_000_000, "response size")
        output.seek(0)
        return output.read()

def expected_report():
    return {"format": "blobora-checkout-lab-v1", "repository": REPO,
            "repository_id": REPO_ID, "event": "push", "ref": REF,
            "run_id": RUN, "run_attempt": ATTEMPT, "job_key": "checkout-evidence",
            "workflow": WORKFLOW, "workflow_sha": SHA, "expected_sha": SHA,
            "before_sha": SHA, "after_sha": SHA, "control": "git-commit-type-v1",
            "result": "success"}

def gh_version_supported(raw):
    match = re.match(rb"^gh version ([0-9]+)\.([0-9]+)\.([0-9]+)(?: |\n|$)", raw)
    return bool(match and tuple(map(int, match.groups())) >= MIN_GH)

def verify(get_json, verify_signature):
    run = get_json(f"/repos/{REPO}/actions/runs/{RUN}/attempts/{ATTEMPT}")
    for key, value in {"id": RUN, "run_attempt": ATTEMPT, "head_sha": SHA,
                       "event": "push", "head_branch": "main", "path": WORKFLOW,
                       "status": "completed", "conclusion": "success"}.items():
        require(type(run.get(key)) is type(value) and run.get(key) == value, "run")
    require(run["repository"]["id"] == REPO_ID and
            run["head_repository"]["id"] == REPO_ID, "repository IDs")
    jobs = get_json(f"/repos/{REPO}/actions/runs/{RUN}/attempts/{ATTEMPT}/jobs?per_page=100&page=1")
    require(type(jobs["total_count"]) is int and jobs["total_count"] == 1
            and isinstance(jobs["jobs"], list) and len(jobs["jobs"]) == 1, "unique job")
    job = jobs["jobs"][0]
    for key, value in {"id": JOB, "run_id": RUN, "run_attempt": ATTEMPT,
                       "head_sha": SHA, "name": "Checkout evidence lab",
                       "status": "completed", "conclusion": "success"}.items():
        require(type(job.get(key)) is type(value) and job.get(key) == value, "job")
    report = expected_report()
    data = (json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n").encode()
    require(hashlib.sha256(data).hexdigest() == DIGEST, "canonical report digest")
    entries = verify_signature(data)
    require(isinstance(entries, list) and len(entries) == 1, "unique verified attestation")
    check_result(entries[0], report)
    return _duration(job)

def verify_signature(data):
    executable = shutil.which("gh")
    require(executable and os.path.isabs(executable), "gh unavailable")
    with tempfile.TemporaryDirectory() as tmp:
        require(gh_version_supported(run_gh(executable, tmp, "--version")), "gh version")
        path = pathlib.Path(tmp) / "report.json"
        path.write_bytes(data)
        flags = ["--repo", REPO, "--signer-workflow", f"{REPO}/{WORKFLOW}",
                 "--source-ref", REF, "--source-digest", SHA, "--signer-digest", SHA,
                 "--deny-self-hosted-runners", "--predicate-type", TYPE, "--format", "json"]
        return json.loads(run_gh(executable, tmp, "attestation", "verify", str(path), *flags))

def check_result(entry, report):
    result = entry["verificationResult"]
    cert = result["signature"]["certificate"]
    uri = f"https://github.com/{REPO}/{WORKFLOW}@{REF}"
    expected = {"issuer": "https://token.actions.githubusercontent.com",
                "subjectAlternativeName": uri, "buildSignerURI": uri,
                "buildSignerDigest": SHA, "buildConfigURI": uri,
                "buildConfigDigest": SHA, "runnerEnvironment": "github-hosted",
                "sourceRepositoryURI": f"https://github.com/{REPO}",
                "sourceRepositoryIdentifier": str(REPO_ID),
                "sourceRepositoryDigest": SHA, "sourceRepositoryRef": REF,
                "buildTrigger": "push",
                "runInvocationURI": f"https://github.com/{REPO}/actions/runs/{RUN}/attempts/{ATTEMPT}"}
    for key, value in expected.items():
        require(cert.get(key) == value, "certificate " + key)
    require(isinstance(result.get("verifiedTimestamps"), list) and bool(result["verifiedTimestamps"]), "verified timestamp")
    statement = result["statement"]
    require(statement["predicateType"] == TYPE, "predicate type")
    require(json.dumps(statement["predicate"], sort_keys=True) == json.dumps(report, sort_keys=True), "predicate")
    require(statement["subject"] == [{"name": "report.json", "digest": {"sha256": DIGEST}}],
            "subject")


def collect(get_json=None, signature_verifier=None):
    """Emit contract v1 only for this fixed historical lab control."""
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    get_json = get_json or (lambda path: api_get_json(path, token))
    signature_verifier = signature_verifier or verify_signature
    status, reason, evidence = "unknown", "sha_unverified", None
    try:
        duration = verify(get_json, signature_verifier)
        status, reason = "passed", "job_success"
        evidence = {"provider": "github_actions", "workflow_file": WORKFLOW,
                    "run_id": RUN, "run_attempt": ATTEMPT, "job_id": JOB,
                    "event": "push", "reported_head_sha": SHA, "tested_sha": SHA,
                    "sha_basis": "verified_checkout", "duration_seconds": duration}
    except (VerificationError, EvidenceError, OSError, subprocess.SubprocessError,
            ValueError, TypeError, KeyError, AttributeError, IndexError):
        # No raw remote data, subprocess stderr, or credential in output.
        pass
    return {"schema_version": 1, "repository": REPO, "requested_sha": SHA,
            "collected_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "checks": [{"check_id": CHECK_ID, "status": status, "reason": reason, "evidence": evidence}]}

def main():
    parser = argparse.ArgumentParser(description="Vérification ponctuelle du laboratoire CI approuvé.")
    parser.parse_args()
    report = collect()
    print(json.dumps(report, separators=(",", ":"), ensure_ascii=True))
    return 0 if report["checks"][0]["status"] == "passed" else 1

if __name__ == "__main__":
    sys.exit(main())
