#!/usr/bin/env python3
"""Read the Portal storage report as data; never execute project code."""
import argparse
import json
import re
import sys
from pathlib import Path

MAX_BYTES = 65536


def parse_report(raw):
    data = json.loads(raw)
    if not isinstance(data, dict) or type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        raise ValueError("version de rapport non prise en charge")
    instance = data.get("instance")
    if not isinstance(instance, str) or not re.fullmatch(r"[a-z0-9-]{1,36}", instance):
        raise ValueError("instance invalide")
    if not {"filesystem", "host_free_bytes"} <= data.keys():
        raise ValueError("champs de rapport manquants")
    fs = data.get("filesystem")
    if fs is not None and (not isinstance(fs, str) or not re.fullmatch(r"[a-z0-9_-]{1,32}", fs)):
        raise ValueError("système de fichiers invalide")
    free = data.get("host_free_bytes")
    if free is not None and (type(free) is not int or not 0 <= free <= 2**64 - 1):
        raise ValueError("capacité invalide")
    points = data.get("mount_points")
    if not isinstance(points, list) or len(points) != 2:
        raise ValueError("points de montage invalides")
    states = {}
    for point in points:
        if not isinstance(point, dict) or point.get("name") not in ("var", "vendor") or point.get("state") not in ("symlink", "directory", "not_directory", "missing", "unknown"):
            raise ValueError("point de montage invalide")
        states[point["name"]] = point["state"]
    if set(states) != {"var", "vendor"}:
        raise ValueError("points de montage incomplets")
    volumes = data.get("volumes")
    expected = {f"{instance}-{suffix}" for suffix in ("app-var", "app-vendor", "db-donnees")}
    if not isinstance(volumes, dict) or set(volumes) != expected or any(v not in ("present", "absent", "unknown") for v in volumes.values()):
        raise ValueError("inventaire des volumes invalide")
    for key in ("host_var_contains_data", "exfat_virtiofs_risk"):
        if key not in data or (data[key] is not None and type(data[key]) is not bool):
            raise ValueError("indicateur invalide")
    if data.get("write_probe") not in ("not_run", "passed", "failed", "unavailable") or data.get("recommendation") not in ("manual_review", "native_storage_candidate"):
        raise ValueError("état de diagnostic non pris en charge")
    return data


def render(data):
    labels = {"directory": "répertoire", "symlink": "lien symbolique", "not_directory": "pas un répertoire", "missing": "absent", "unknown": "non vérifié", "present": "présent", "absent": "absent"}
    boolean = {True: "oui", False: "non", None: "non vérifié"}
    lines = [
        f"Instance : {data['instance']}",
        f"Système de fichiers : {data['filesystem'] or 'non vérifié'}",
        "Espace libre hôte : " + ("non vérifié" if data["host_free_bytes"] is None else f"{data['host_free_bytes'] / 2**30:.2f} Gio"),
        f"Données hôte dans var : {boolean[data['host_var_contains_data']]}",
        f"Risque exFAT/VirtioFS signalé : {boolean[data['exfat_virtiofs_risk']]}",
    ]
    lines.extend(f"Montage {p['name']} : {labels[p['state']]}" for p in data["mount_points"])
    lines.extend(f"Volume {name} : {labels[state]}" for name, state in sorted(data["volumes"].items()))
    probes = {"not_run": "non exécutée", "passed": "réussie selon le rapport", "failed": "échec signalé", "unavailable": "indisponible"}
    lines.append("Sonde d'écriture : " + probes[data["write_probe"]])
    lines.append("Recommandation : " + ("candidat au profil natif, à vérifier" if data["recommendation"] == "native_storage_candidate" else "examen manuel"))
    lines.append("Rapport importé : ni compatibilité ni disponibilité vérifiées par le Manager.")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    try:
        if not args.report.is_file():
            raise ValueError("fichier de rapport requis")
        with args.report.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("rapport trop volumineux")
        print(render(parse_report(raw)))
    except (OSError, ValueError, UnicodeError, RecursionError):
        print("Rapport de stockage invalide ou inaccessible.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
