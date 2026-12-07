#!/usr/bin/env python3
"""Diagnostic sûr des manifestes d'environnement Blobora (stdlib uniquement)."""
import argparse, json, os, re, shutil, subprocess, sys

SCHEMA_VERSION = 1
PLATFORMS = {"darwin": "macos", "linux": "linux", "win32": "windows"}
PROBES = {
    "git.version": ("git", "git", ["--version"]),
    "python.version": ("python3", sys.executable, ["--version"]),
    "mkdocs.version": ("mkdocs", "mkdocs", ["--version"]),
    "node.version": ("node", "node", ["--version"]),
}
IDENTIFIER = re.compile(r"^[A-Za-z0-9._+-]+$")
VERSION_TOKEN = re.compile(r"\d+(?:\.\d+)*")


def inside_root(root, candidate):
    root_real, candidate_real = os.path.realpath(root), os.path.realpath(candidate)
    try:
        return os.path.commonpath([root_real, candidate_real]) == root_real
    except ValueError:
        return False


def version_parts(value):
    match = VERSION_TOKEN.search(value or "")
    if not match:
        return None
    parts = [int(part) for part in match.group(0).split(".")]
    while len(parts) > 1 and parts[-1] == 0:
        parts.pop()
    return tuple(parts)


def version_satisfies(actual, constraint):
    if not constraint:
        return True
    scheme = constraint.get("scheme", "opaque")
    if scheme == "opaque":
        return actual == constraint.get("exact")
    actual_parts = version_parts(actual)
    if actual_parts is None:
        return None
    exact = constraint.get("exact")
    if exact is not None:
        expected = version_parts(exact)
        return actual == exact if expected is None else actual_parts == expected
    minimum, maximum = constraint.get("minimum"), constraint.get("maximum")
    if minimum is not None:
        expected = version_parts(minimum)
        if expected is None or actual_parts < expected:
            return False
    if maximum is not None:
        expected = version_parts(maximum)
        if expected is None or actual_parts > expected:
            return False
    return True


def validate_manifest(data):
    errors = []
    if not isinstance(data, dict):
        return ["La racine JSON doit être un objet."]
    if data.get("schema_version") != SCHEMA_VERSION:
        errors.append("schema_version doit valoir 1.")
    if not isinstance(data.get("project"), str) or not data.get("project", "").strip():
        errors.append("Le champ project est obligatoire.")
    requirements = data.get("requirements")
    if not isinstance(requirements, list):
        return errors + ["requirements doit être un tableau."]
    seen = set()
    categories = {"runtime", "sdk", "cli", "library", "service", "hardware", "application", "toolchain"}
    scopes_allowed = {"development", "build", "test", "runtime", "deploy", "documentation", "operation"}
    platforms_allowed = {"macos", "linux", "windows", "android", "ios", "web", "all"}
    for index, item in enumerate(requirements):
        prefix = "requirements[%d]" % index
        if not isinstance(item, dict):
            errors.append(prefix + " doit être un objet.")
            continue
        for field in ("id", "name", "category", "purpose", "scopes", "required", "platforms"):
            if field not in item:
                errors.append(prefix + " : champ manquant " + field + ".")
        identifier = item.get("id")
        if not isinstance(identifier, str) or not re.match(r"^[a-z0-9][a-z0-9._-]*$", identifier):
            errors.append(prefix + " : identifiant invalide.")
        elif identifier in seen:
            errors.append(prefix + " : identifiant dupliqué " + identifier + ".")
        else:
            seen.add(identifier)
        category = item.get("category")
        if not isinstance(category, str) or category not in categories:
            errors.append(prefix + " : catégorie invalide.")
        for field in ("name", "purpose"):
            if not isinstance(item.get(field), str) or not item.get(field, "").strip():
                errors.append(prefix + " : " + field + " doit être une chaîne non vide.")
        scopes = item.get("scopes")
        if not isinstance(scopes, list) or not scopes or any(not isinstance(x, str) or x not in scopes_allowed for x in scopes):
            errors.append(prefix + " : scopes invalides.")
        platforms = item.get("platforms")
        if not isinstance(platforms, list) or not platforms or any(not isinstance(x, str) or x not in platforms_allowed for x in platforms):
            errors.append(prefix + " : plateformes invalides.")
        if not isinstance(item.get("required"), bool):
            errors.append(prefix + " : required doit être booléen.")
        detection = item.get("detection", {"type": "manual"})
        if not isinstance(detection, dict) or detection.get("type") not in ("executable", "project_file", "manual"):
            errors.append(prefix + " : détection invalide.")
            continue
        kind = detection.get("type")
        if kind == "executable":
            command = detection.get("command")
            if not isinstance(command, str) or not IDENTIFIER.match(command):
                errors.append(prefix + " : nom d'exécutable invalide.")
        elif kind == "project_file":
            path = detection.get("path")
            normalized = path.replace("\\", "/") if isinstance(path, str) else ""
            if not normalized or os.path.isabs(path) or ".." in normalized.split("/"):
                errors.append(prefix + " : chemin de fichier projet invalide.")
        version = item.get("version")
        if version is not None:
            if not isinstance(version, dict) or version.get("scheme", "opaque") not in ("semver", "numeric", "opaque"):
                errors.append(prefix + " : contrainte de version invalide.")
            elif not any(key in version for key in ("minimum", "maximum", "exact")):
                errors.append(prefix + " : contrainte de version vide.")
    return errors


def probe_version(probe_id, expected_command=None):
    definition = PROBES.get(probe_id)
    if definition is None:
        return None
    registered_command, executable, arguments = definition
    if expected_command is not None and expected_command != registered_command:
        return None
    resolved = shutil.which(executable) if os.path.basename(executable) == executable else executable
    if not resolved:
        return None
    try:
        result = subprocess.run([resolved] + arguments, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, universal_newlines=True, timeout=5, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    match = VERSION_TOKEN.search(result.stdout or "")
    return match.group(0) if match else None


def diagnose_requirement(item, root, platform):
    name = item.get("name", item.get("id", "Composant"))
    required = item.get("required") is True
    platforms = item.get("platforms", [])
    if "all" not in platforms and platform not in platforms:
        return "HORS PLATEFORME", name + " — non concerné sur " + platform
    detection = item.get("detection", {"type": "manual"})
    kind = detection.get("type")
    if kind == "manual":
        return "À VÉRIFIER", name + " — vérification humaine nécessaire"
    if kind == "project_file":
        relative = detection.get("path", "")
        candidate = os.path.join(root, relative)
        if not inside_root(root, candidate):
            return "REFUSÉ", name + " — chemin sortant du dépôt ou lien symbolique non sûr"
        if os.path.isfile(candidate):
            return "PRÉSENT", name + " — fichier " + relative
        return ("MANQUANT" if required else "FACULTATIF ABSENT"), name + " — fichier absent : " + relative
    command = detection.get("command", "")
    if not shutil.which(command):
        status = "MANQUANT" if required else "FACULTATIF ABSENT"
        return status, name + " — exécutable introuvable : " + command
    probe_id = detection.get("version_probe")
    actual = probe_version(probe_id, command) if probe_id else None
    constraint = item.get("version")
    if constraint and actual is None:
        return "VERSION INCONNUE", name + " — présent (" + command + "), version non vérifiable"
    if constraint:
        compatible = version_satisfies(actual, constraint)
        if compatible is False:
            return "VERSION INCOMPATIBLE", name + " — version " + actual
        if compatible is None:
            return "VERSION INCONNUE", name + " — version non comparable"
    return "PRÉSENT", name + " — " + command + (" — version " + actual if actual else "")


def main():
    parser = argparse.ArgumentParser(description="Contrôle non exécutable d'un manifeste Blobora.")
    parser.add_argument("--repo-root", required=True)
    args = parser.parse_args()
    root = os.path.realpath(args.repo_root)
    manifest = os.path.join(root, ".blobora-environment.json")
    print("  Projet : " + os.path.basename(root))
    if not inside_root(root, manifest) or not os.path.isfile(manifest):
        print("  [AVERTISSEMENT] Manifeste absent ou chemin non sûr.")
        return 2
    try:
        with open(manifest, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError) as error:
        print("  [ERREUR] Manifeste illisible ou JSON invalide : " + str(error))
        return 2
    errors = validate_manifest(data)
    if errors:
        print("  [ERREUR] Manifeste invalide :")
        for error in errors:
            print("    - " + error)
        return 2
    print("  Manifeste valide — " + data["project"])
    platform = PLATFORMS.get(sys.platform, "unknown")
    if platform == "unknown":
        print("  [AVERTISSEMENT] Plateforme non reconnue : " + sys.platform)
    for item in data["requirements"]:
        status, message = diagnose_requirement(item, root, platform)
        print("  [" + status + "] " + message)
    return 0


if __name__ == "__main__":
    sys.exit(main())
