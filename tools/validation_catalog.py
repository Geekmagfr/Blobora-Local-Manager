#!/usr/bin/env python3
"""Lecture sûre du catalogue déclaratif de validations Blobora (stdlib uniquement)."""
import argparse
import json
import os
import re
import sys

CATALOG_NAME = ".blobora-validation.json"
SCHEMA_VERSION = 1
ROOT_KEYS = {"schema_version", "project", "description", "checks"}
CHECK_KEYS = {
    "id", "name", "description", "category", "level",
    "gate", "required", "platforms", "execution",
}
EXECUTION_KEYS = {"mode", "workflow_file", "job_name"}
CATEGORIES = {
    "code", "tests", "compatibility", "security",
    "contracts", "documentation", "delivery", "infrastructure",
}
LEVELS = {"pr_fast", "pr_full", "compatibility", "release", "maintenance"}
GATES = {"blocking", "advisory", "manual"}
PLATFORMS = {"macos", "linux", "windows", "android", "ios", "web", "all"}
IDENTIFIER = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
WORKFLOW = re.compile(r"^\.github/workflows/[A-Za-z0-9._/-]+\.ya?ml$")


def validate_catalog(data):
    """Valide le contrat CI-03 v1 sans dépendance JSON Schema externe."""
    errors = []
    if not isinstance(data, dict):
        return ["La racine JSON doit être un objet."]
    unknown = set(data) - ROOT_KEYS
    if unknown:
        errors.append("Propriétés inconnues à la racine : " + ", ".join(sorted(unknown)))
    missing = {"schema_version", "project", "checks"} - set(data)
    if missing:
        errors.append("Champs obligatoires absents : " + ", ".join(sorted(missing)))
    if type(data.get("schema_version")) is not int or data.get("schema_version") != SCHEMA_VERSION:
        errors.append("schema_version doit valoir 1.")
    if not isinstance(data.get("project"), str) or not data.get("project", "").strip():
        errors.append("project doit être une chaîne non vide.")
    if "description" in data and not isinstance(data["description"], str):
        errors.append("description doit être une chaîne.")
    checks = data.get("checks")
    if not isinstance(checks, list):
        errors.append("checks doit être un tableau.")
        return errors

    seen = set()
    for index, check in enumerate(checks):
        prefix = "checks[%d]" % index
        if not isinstance(check, dict):
            errors.append(prefix + " doit être un objet.")
            continue
        unknown = set(check) - CHECK_KEYS
        if unknown:
            errors.append(prefix + " : propriétés inconnues : " + ", ".join(sorted(unknown)))
        missing = CHECK_KEYS - set(check)
        if missing:
            errors.append(prefix + " : champs obligatoires absents : " + ", ".join(sorted(missing)))
        identifier = check.get("id")
        if not isinstance(identifier, str) or not IDENTIFIER.match(identifier):
            errors.append(prefix + " : identifiant invalide.")
        elif identifier in seen:
            errors.append(prefix + " : identifiant dupliqué " + identifier + ".")
        else:
            seen.add(identifier)
        for field in ("name", "description"):
            if not isinstance(check.get(field), str) or not check.get(field, "").strip():
                errors.append(prefix + " : " + field + " doit être une chaîne non vide.")
        category = check.get("category")
        if not isinstance(category, str) or category not in CATEGORIES:
            errors.append(prefix + " : catégorie invalide.")
        level = check.get("level")
        if not isinstance(level, str) or level not in LEVELS:
            errors.append(prefix + " : niveau invalide.")
        gate = check.get("gate")
        if not isinstance(gate, str) or gate not in GATES:
            errors.append(prefix + " : gate invalide.")
        if not isinstance(check.get("required"), bool):
            errors.append(prefix + " : required doit être booléen.")
        platforms = check.get("platforms")
        platforms_valid = (
            isinstance(platforms, list)
            and bool(platforms)
            and all(isinstance(value, str) and value in PLATFORMS for value in platforms)
            and len(platforms) == len(set(platforms))
        )
        if not platforms_valid:
            errors.append(prefix + " : plateformes invalides ou dupliquées.")

        execution = check.get("execution")
        if not isinstance(execution, dict):
            errors.append(prefix + " : execution doit être un objet.")
            continue
        unknown = set(execution) - EXECUTION_KEYS
        if unknown:
            errors.append(prefix + " : propriétés execution inconnues : " + ", ".join(sorted(unknown)))
        mode = execution.get("mode")
        if mode == "github_actions":
            if set(execution) != EXECUTION_KEYS:
                errors.append(prefix + " : github_actions exige workflow_file et job_name, sans autre champ.")
            workflow = execution.get("workflow_file")
            if (not isinstance(workflow, str) or not WORKFLOW.match(workflow)
                    or ".." in workflow.split("/")):
                errors.append(prefix + " : référence workflow invalide.")
            if not isinstance(execution.get("job_name"), str) or not execution.get("job_name", "").strip():
                errors.append(prefix + " : job_name doit être une chaîne non vide.")
            if check.get("gate") not in ("blocking", "advisory"):
                errors.append(prefix + " : un contrôle GitHub Actions doit être blocking ou advisory.")
        elif mode == "manual":
            if set(execution) != {"mode"}:
                errors.append(prefix + " : une validation manuelle ne peut référencer un workflow/job.")
            if check.get("gate") != "manual":
                errors.append(prefix + " : une validation manuelle doit utiliser gate=manual.")
        else:
            errors.append(prefix + " : mode d'exécution invalide.")
    return errors


def load_catalog(repo_root):
    """Retourne (catalogue, erreurs, chemin) ; absence = catalogue facultatif."""
    root = os.path.realpath(repo_root)
    path = os.path.join(root, CATALOG_NAME)
    if os.path.islink(path):
        return None, ["Le catalogue ne peut pas être un lien symbolique."], path
    if not os.path.isfile(path):
        return None, [], path
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError) as error:
        return None, ["Catalogue illisible ou JSON invalide : " + str(error)], path
    errors = validate_catalog(data)
    return (data if not errors else None), errors, path


def current_platform():
    if sys.platform == "darwin":
        return "macos"
    if sys.platform.startswith("linux"):
        return "linux"
    if sys.platform in ("win32", "cygwin"):
        return "windows"
    return "unknown"


def display_catalog(catalog, platform, evidence=None):
    """Affiche les états normalisés sans inférer de preuve absente."""
    labels = {
        "passed": "PASSED",
        "failed": "FAILED",
        "skipped": "SKIPPED",
        "not_applicable": "NOT APPLICABLE",
        "manual_required": "MANUAL REQUIRED",
        "pending": "EN COURS",
        "not_collected": "PREUVE NON COLLECTÉE",
        "unknown": "ÉTAT INCONNU",
    }
    print("  Catalogue valide — " + catalog["project"])
    checks = catalog["checks"]
    print("  Contrôles déclarés : %d" % len(checks))
    for check in checks:
        if "all" not in check["platforms"] and platform not in check["platforms"]:
            status = "not_applicable"
        elif check["execution"]["mode"] == "manual":
            status = "manual_required"
        elif evidence is not None:
            status = evidence.get(check["id"], {}).get("status", "not_collected")
        else:
            status = "not_collected"
        print("  [%s] %s — %s (%s)" % (
            labels.get(status, labels["unknown"]), check["name"], check["id"], check["level"]
        ))
        if check["execution"]["mode"] == "github_actions":
            print("      Référence : %s / %s" % (
                check["execution"]["workflow_file"], check["execution"]["job_name"]
            ))
            detail = (evidence or {}).get(check["id"], {}).get("detail")
            if detail:
                print("      Preuve : " + detail)
            run_url = (evidence or {}).get(check["id"], {}).get("run_url")
            if run_url:
                print("      Run : " + run_url)


def main():
    parser = argparse.ArgumentParser(
        description="Lecture non exécutable d'un catalogue de validations Blobora."
    )
    parser.add_argument("--repo-root", required=True)
    parser.add_argument(
        "--collect-evidence", action="store_true",
        help="Collecte en lecture seule les preuves GitHub Actions du HEAD local."
    )
    args = parser.parse_args()
    catalog, errors, path = load_catalog(args.repo_root)
    if not os.path.exists(path) and not errors:
        print("  Aucun catalogue de validations déclaré (facultatif).")
        return 0
    if errors:
        print("  [ERREUR] Catalogue invalide :")
        for error in errors:
            print("    - " + error)
        return 2
    print("  Fichier : " + CATALOG_NAME)
    evidence = None
    if args.collect_evidence and any(
        check.get("execution", {}).get("mode") == "github_actions"
        for check in catalog.get("checks", [])
    ):
        try:
            from github_actions_evidence import collect_for_repository
            sha, evidence = collect_for_repository(args.repo_root, catalog)
            print("  Commit analysé : " + sha)
            print("  États fournisseur : checkout réellement testé non attesté.")
        except Exception as error:
            # La collecte est facultative : une panne réseau/auth ne rend pas
            # le catalogue invalide et ne peut jamais être assimilée à un succès.
            print("  [INFO] Preuves GitHub Actions indisponibles : " + str(error))
            evidence = {}
    display_catalog(catalog, current_platform(), evidence)
    return 0


if __name__ == "__main__":
    sys.exit(main())
