#!/usr/bin/env python3
"""Collecte en lecture seule de preuves GitHub Actions pour un commit exact.

Le catalogue reste déclaratif : seules les routes GitHub Actions fixes de lecture
sont appelées. Aucune commande issue du dépôt n'est exécutée.
"""
from datetime import datetime, timezone
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

API_ROOT = "https://api.github.com"
API_TIMEOUT = 8
API_PAGE_SIZE = 100
API_MAX_PAGES = 10
REPOSITORY = re.compile(r"^([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?$")
WORKFLOW_SUFFIX = re.compile(r"@refs/.*$")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise EvidenceError("Redirection API refusée")


class EvidenceError(Exception):
    """Erreur de collecte sans divulgation de jeton."""


def parse_repository_slug(remote):
    """Valide et normalise un remote HTTPS ou SSH de github.com."""
    if remote.startswith("git@github.com:"):
        remote = remote[len("git@github.com:"):]
    else:
        parsed = urllib.parse.urlparse(remote)
        if parsed.scheme != "https" or parsed.hostname != "github.com":
            raise EvidenceError("remote origin non hébergé sur github.com")
        remote = parsed.path.lstrip("/")
    match = REPOSITORY.match(remote.rstrip("/"))
    if not match:
        raise EvidenceError("format du remote GitHub non reconnu")
    return match.group(1) + "/" + match.group(2)


def repository_slug(repo_root):
    """Déduit owner/repo depuis origin, sans shell ni commande du catalogue."""
    result = subprocess.run(
        ["git", "-C", repo_root, "remote", "get-url", "origin"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True,
        timeout=5, check=False,
    )
    if result.returncode != 0:
        raise EvidenceError("remote Git origin indisponible")
    return parse_repository_slug(result.stdout.strip())


def local_head_sha(repo_root):
    result = subprocess.run(
        ["git", "-C", repo_root, "rev-parse", "--verify", "HEAD"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True,
        timeout=5, check=False,
    )
    if result.returncode != 0:
        raise EvidenceError("HEAD Git indisponible")
    sha = result.stdout.strip()
    if not re.match(r"^[0-9a-f]{40}$", sha):
        raise EvidenceError("SHA HEAD invalide")
    return sha


def api_get_json(path, token=None):
    """GET HTTPS vers une route API fixe ; jamais de redirection vers un autre hôte."""
    if not path.startswith("/repos/") or "://" in path:
        raise EvidenceError("route API refusée")
    request = urllib.request.Request(
        API_ROOT + path,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "Blobora-Local-Manager",
        },
    )
    if token:
        request.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=API_TIMEOUT) as response:
            if response.geturl().split("/")[2] != "api.github.com":
                raise EvidenceError("hôte API inattendu")
            body = response.read(10 * 1024 * 1024 + 1)
            if len(body) > 10 * 1024 * 1024:
                raise EvidenceError("Réponse API trop volumineuse")
            return json.loads(body.decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError) as error:
        code = getattr(error, "code", None)
        if code in (401, 403, 404):
            raise EvidenceError("GitHub API refuse la collecte (authentification, droits ou dépôt)")
        raise EvidenceError("GitHub API indisponible ou réponse invalide")


def workflow_path(run):
    path = run.get("path", "")
    return WORKFLOW_SUFFIX.sub("", path)


def _latest(items):
    return sorted(
        items,
        key=lambda item: (item.get("created_at", ""), int(item.get("run_attempt") or 1)),
        reverse=True,
    )[0]


def _job_status(jobs):
    conclusions = [job.get("conclusion") for job in jobs]
    if any(job.get("status") != "completed" for job in jobs):
        return "pending"
    if "failure" in conclusions or "timed_out" in conclusions or "action_required" in conclusions:
        return "failed"
    if all(value == "success" for value in conclusions):
        return "passed"
    if all(value == "skipped" for value in conclusions):
        return "skipped"
    if all(value in ("success", "skipped") for value in conclusions) and "skipped" in conclusions:
        return "skipped"
    # neutral, cancelled et toute conclusion inconnue ne sont jamais des succès.
    return "unknown"


def _fetch_all_pages(get_json, path, collection_key):
    """Lit toutes les pages API, avec une borne explicite contre les boucles infinies."""
    items = []
    for page in range(1, API_MAX_PAGES + 1):
        separator = "&" if "?" in path else "?"
        payload = get_json(
            path + separator + urllib.parse.urlencode({
                "per_page": API_PAGE_SIZE, "page": page,
            })
        )
        if not isinstance(payload, dict) or not isinstance(payload.get(collection_key), list):
            raise EvidenceError("réponse GitHub Actions mal formée")
        batch = payload[collection_key]
        if len(batch) > API_PAGE_SIZE or any(not isinstance(item, dict) for item in batch):
            raise EvidenceError("réponse GitHub Actions mal formée")
        items.extend(batch)
        if len(batch) < API_PAGE_SIZE:
            total = payload.get("total_count")
            if total is not None and (type(total) is not int or total != len(items)):
                raise EvidenceError("pagination GitHub Actions incohérente")
            return items
    raise EvidenceError("pagination GitHub Actions tronquée : limite de sécurité atteinte")


def collect_catalog_evidence(repo, sha, catalog, token=None, get_json=None):
    """Retourne un état par identifiant de contrôle ; aucune preuve n'est extrapolée."""
    get_json = get_json or (lambda path: api_get_json(path, token))
    checks = [
        check for check in catalog.get("checks", [])
        if check.get("execution", {}).get("mode") == "github_actions"
    ]
    results = {}
    if not checks:
        return results

    encoded_repo = urllib.parse.quote(repo, safe="/")
    query = urllib.parse.urlencode({"head_sha": sha})
    try:
        runs = _fetch_all_pages(
            get_json, "/repos/" + encoded_repo + "/actions/runs?" + query,
            "workflow_runs",
        )
        # Défense en profondeur : le paramètre head_sha ne remplace jamais
        # la vérification locale du SHA retourné par GitHub.
        runs = [run for run in runs if run.get("head_sha") == sha]
        selected = {}
        for check in checks:
            workflow = check["execution"]["workflow_file"]
            candidates = [run for run in runs if workflow_path(run) == workflow]
            if candidates:
                selected[check["id"]] = _latest(candidates)

        jobs_cache = {}
        for check in checks:
            run = selected.get(check["id"])
            if not run:
                results[check["id"]] = {
                    "status": "not_collected",
                    "detail": "Aucune exécution trouvée pour ce workflow et ce SHA.",
                }
                continue
            if run.get("status") != "completed":
                results[check["id"]] = {
                    "status": "pending",
                    "detail": "Exécution GitHub Actions encore en cours.",
                }
                continue
            run_id = run.get("id")
            if not isinstance(run_id, int):
                results[check["id"]] = {"status": "not_collected", "detail": "Identifiant de run absent."}
                continue
            if run_id not in jobs_cache:
                jobs_path = "/repos/" + encoded_repo + "/actions/runs/" + str(run_id) + "/jobs"
                jobs_cache[run_id] = _fetch_all_pages(get_json, jobs_path, "jobs")
            expected_name = check["execution"]["job_name"]
            matching = [
                job for job in jobs_cache[run_id]
                if job.get("name") == expected_name
            ]
            if not matching:
                results[check["id"]] = {
                    "status": "not_collected",
                    "detail": "Job exact absent de cette exécution.",
                }
                continue
            status = _job_status(matching)
            results[check["id"]] = {
                "status": status,
                "detail": "Run #%s, tentative %s." % (run_id, run.get("run_attempt") or 1),
                "run_id": run_id,
                "run_url": run.get("html_url", ""),
            }
    except (EvidenceError, KeyError, TypeError, ValueError, AttributeError) as error:
        message = str(error) if isinstance(error, EvidenceError) else "Réponse GitHub Actions mal formée"
        for check in checks:
            results[check["id"]] = {"status": "not_collected", "detail": message}
    return results


def _positive_id(value):
    return type(value) is int and value > 0


def _utc(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", value):
        raise ValueError("invalid timestamp")
    return datetime.fromisoformat(value[:-1] + "+00:00")


def _duration(job):
    try:
        seconds = (_utc(job.get("completed_at")) - _utc(job.get("started_at"))).total_seconds()
        return int(seconds) if seconds >= 0 else None
    except ValueError:
        return None


def collect_compact_evidence(repo, sha, catalog, token=None, get_json=None):
    """CI-04.5 v1: provider metadata is not checkout attestation."""
    if (not isinstance(repo, str) or len(repo) > 200
            or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo)
            or any(part in (".", "..") for part in repo.split("/"))
            or not isinstance(sha, str) or not re.fullmatch(r"[a-f0-9]{40}", sha)):
        raise EvidenceError("Dépôt ou SHA invalide")
    checks = catalog.get("checks") if isinstance(catalog, dict) else None
    if not isinstance(checks, list) or len(checks) > 1000:
        raise EvidenceError("Catalogue incompatible avec le rapport v1")
    seen = set()
    for check in checks:
        try:
            identifier = check["id"]
            execution = check["execution"]
            mode = execution["mode"]
            valid = (isinstance(identifier, str) and len(identifier) <= 128
                     and re.fullmatch(r"[a-z0-9][a-z0-9._-]*", identifier)
                     and identifier not in seen)
            if mode == "github_actions":
                workflow = execution["workflow_file"]
                name = execution["job_name"]
                valid = (valid and isinstance(workflow, str) and len(workflow) <= 256
                         and re.fullmatch(r"\.github/workflows/[A-Za-z0-9_-][A-Za-z0-9_.-]*\.ya?ml", workflow)
                         and isinstance(name, str) and bool(name.strip()))
            elif mode != "manual":
                valid = False
            if not valid:
                raise ValueError()
            seen.add(identifier)
        except (KeyError, TypeError, ValueError):
            raise EvidenceError("Catalogue incompatible avec le rapport v1") from None

    get_json = get_json or (lambda path: api_get_json(path, token))
    prefix = "/repos/" + repo + "/actions/runs"
    runs = []
    runs_error = False
    if any(c["execution"]["mode"] == "github_actions" for c in checks):
        try:
            runs = _fetch_all_pages(get_json, prefix + "?head_sha=" + sha, "workflow_runs")
        except EvidenceError:
            runs_error = True

    jobs_cache = {}

    def collect(check):
        execution = check["execution"]
        if execution["mode"] == "manual":
            return "manual_required", "manual_check", None
        if runs_error:
            return "not_collected", "api_unavailable", None
        workflow = execution["workflow_file"]
        candidates = [r for r in runs if r.get("head_sha") == sha and workflow_path(r) == workflow]
        if not candidates:
            return "not_collected", "no_run", None
        for run in candidates:
            if not _positive_id(run.get("id")) or not _positive_id(run.get("run_attempt")):
                return "unknown", "invalid_response", None
        key = lambda r: _utc(r.get("created_at"))
        latest_key = max(map(key, candidates))
        latest = [r for r in candidates if key(r) == latest_key]
        if len({r["id"] for r in latest}) == 1:
            attempt = max(r["run_attempt"] for r in latest)
            latest = [r for r in latest if r["run_attempt"] == attempt]
        if len(latest) != 1:
            return "unknown", "ambiguous", None
        run = latest[0]
        run_id, attempt = run["id"], run["run_attempt"]
        event = run.get("event")
        evidence = {
            "provider": "github_actions", "workflow_file": workflow,
            "run_id": run_id, "run_attempt": attempt, "job_id": None,
            "event": event if event in ("push", "pull_request", "workflow_dispatch", "schedule") else "other",
            "reported_head_sha": sha, "tested_sha": None,
            "sha_basis": "unverified", "duration_seconds": None,
        }
        pending = ("queued", "in_progress", "requested", "waiting", "pending")
        if run.get("status") in pending:
            return "pending", "run_pending", evidence
        if run.get("status") != "completed":
            return "unknown", "invalid_response", evidence
        cache_key = (run_id, attempt)
        if cache_key not in jobs_cache:
            try:
                jobs_cache[cache_key] = _fetch_all_pages(
                    get_json, "%s/%d/attempts/%d/jobs" % (prefix, run_id, attempt), "jobs")
            except EvidenceError:
                jobs_cache[cache_key] = None
        jobs = jobs_cache[cache_key]
        if jobs is None:
            return "not_collected", "api_unavailable", evidence
        matching = [job for job in jobs if job.get("name") == execution["job_name"]]
        if not matching:
            return "not_collected", "no_job", evidence
        if len(matching) != 1:
            return "unknown", "ambiguous", evidence
        job = matching[0]
        if (not _positive_id(job.get("id"))
                or job.get("run_id", run_id) != run_id
                or job.get("run_attempt", attempt) != attempt
                or job.get("head_sha", sha) != sha):
            return "unknown", "invalid_response", evidence
        evidence["job_id"] = job["id"]
        evidence["duration_seconds"] = _duration(job)
        if job.get("status") in pending:
            return "pending", "run_pending", evidence
        if job.get("status") != "completed":
            return "unknown", "invalid_response", evidence
        # No trusted checkout attestation exists yet, even if the API says success.
        return "unknown", "sha_unverified", evidence

    results = []
    for check in checks:
        try:
            status, reason, evidence = collect(check)
        except (KeyError, TypeError, ValueError, AttributeError):
            status, reason, evidence = "unknown", "invalid_response", None
        results.append({"check_id": check["id"], "status": status, "reason": reason, "evidence": evidence})
    return {"schema_version": 1, "repository": repo, "requested_sha": sha,
            "collected_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "checks": results}


def collect_for_repository(repo_root, catalog):
    """Collecte pour le HEAD local ; l'authentification reste facultative."""
    repo = repository_slug(repo_root)
    sha = local_head_sha(repo_root)
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    return sha, collect_catalog_evidence(repo, sha, catalog, token=token)


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Collecte les preuves GitHub Actions du HEAD local.")
    parser.add_argument("--repo-root", required=True)
    parser.add_argument("--catalog-json", required=True)
    parser.add_argument("--json", action="store_true", help="Rapport compact CI-04.5 v1.")
    args = parser.parse_args()
    try:
        with open(args.catalog_json, "r", encoding="utf-8") as handle:
            catalog = json.load(handle)
        if args.json:
            from validation_catalog import validate_catalog
            if validate_catalog(catalog):
                raise EvidenceError("Catalogue invalide")
            report = collect_compact_evidence(
                repository_slug(args.repo_root), local_head_sha(args.repo_root), catalog,
                token=os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN"))
            print(json.dumps(report, separators=(",", ":"), ensure_ascii=True))
            return 0
        sha, results = collect_for_repository(args.repo_root, catalog)
    except (OSError, ValueError, TypeError, EvidenceError, subprocess.SubprocessError) as error:
        if args.json:
            print("Collecte JSON impossible : entrée locale invalide ou inaccessible.", file=sys.stderr)
            return 2
        print("  Collecte GitHub Actions indisponible : " + str(error))
        return 0
    print("  Preuves GitHub Actions pour HEAD " + sha[:12])
    print("  États fournisseur : checkout réellement testé non attesté.")
    for check in catalog.get("checks", []):
        result = results.get(check.get("id"))
        if result:
            print("  [%s] %s — %s" % (
                result["status"].upper(), check.get("name", check.get("id")), result["detail"]
            ))
    return 0


if __name__ == "__main__":
    sys.exit(main())
