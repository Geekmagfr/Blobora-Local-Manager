#!/usr/bin/env python3
"""Collect storage reports using only an explicitly pinned Portal provider snapshot."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from storage_report import MAX_BYTES, parse_report, render

# Reviewed Portal PR #134, blob 887e1a8f92f52b853ab9247bd8158830796ffc7a.
# A changed provider is refused until the Manager pin is reviewed and updated.
PROVIDER_SHA256 = "1a85b7ca3a809f45fdc521733377dd0f7f2a8cf9b2d3f5295db973b6dd3a68cf"
MAX_PROVIDER_BYTES = 131072
ACTIONS = ("storage", "storage-probe", "native-volume-probe")


def collect(root, instance, action, *, confirmed=False):
    if action not in ACTIONS or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,34}[a-z0-9])?", instance):
        raise ValueError("action ou instance invalide")
    if action != "storage" and not confirmed:
        raise ValueError("confirmation de la sonde active requise")
    root = root.resolve(strict=True)
    provider = root / "tools" / "apple_container_provider.py"
    if not provider.is_file():
        raise ValueError("fournisseur absent")
    with provider.open("rb") as stream:
        snapshot = stream.read(MAX_PROVIDER_BYTES + 1)
    if len(snapshot) > MAX_PROVIDER_BYTES or hashlib.sha256(snapshot).hexdigest() != PROVIDER_SHA256:
        raise ValueError("fournisseur non approuvé : empreinte différente")
    # Execute the verified bytes, not the original path (no check/use race).
    # Isolated Python excludes project paths and user site packages.
    with tempfile.TemporaryDirectory(prefix="blobora-verified-provider-") as directory:
        script = Path(directory) / "provider.py"
        script.write_bytes(snapshot)
        result = subprocess.run(
            [sys.executable, "-I", str(script), action, "--root", str(root), "--instance", instance],
            cwd=directory, stdin=subprocess.DEVNULL, capture_output=True,
            timeout=900, check=False,
        )
    if result.returncode not in (0, 2) or len(result.stdout) > MAX_BYTES:
        raise ValueError("collecte échouée")
    report = parse_report(result.stdout)
    if report["instance"] != instance:
        raise ValueError("instance du rapport inattendue")
    if action == "storage":
        if result.returncode != 0 or report["write_probe"] != "not_run" or "native_volume_probe" in report:
            raise ValueError("rapport passif incohérent")
    else:
        key = "write_probe" if action == "storage-probe" else "native_volume_probe"
        state = report.get(key)
        if state not in ("passed", "failed", "unavailable") or (state == "passed") != (result.returncode == 0):
            raise ValueError("résultat de sonde incohérent")
    return report, result.returncode


def save_report(report, directory, action):
    directory.mkdir(parents=True, exist_ok=True)
    # Unique, exclusive file; no raw provider stderr or unknown report fields.
    allowed = {"schema_version", "instance", "filesystem", "host_free_bytes",
               "mount_points", "host_var_contains_data", "volumes", "exfat_virtiofs_risk",
               "write_probe", "recommendation", "native_volume_probe",
               "native_volume_cleanup", "native_volume_residual"}
    public = {key: value for key, value in report.items() if key in allowed}
    public["mount_points"] = [{key: item[key] for key in ("name", "state")} for item in report["mount_points"]]
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory,
                                     prefix=f"{action}-{stamp}-", suffix=".json", delete=False) as out:
        json.dump(public, out, ensure_ascii=False, indent=2)
        out.write("\n")
        return Path(out.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=ACTIONS)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--instance", required=True)
    parser.add_argument("--logs", type=Path, required=True)
    parser.add_argument("--confirm-active", action="store_true")
    args = parser.parse_args()
    try:
        report, code = collect(args.root, args.instance, args.action, confirmed=args.confirm_active)
        saved = save_report(report, args.logs, args.action)
        print(render(report))
        print(f"Rapport enregistré : {saved}")
        return code
    except (OSError, ValueError, UnicodeError, RecursionError, subprocess.TimeoutExpired) as error:
        # Never relay CLI stderr, which may contain local paths or secrets.
        if isinstance(error, ValueError) and str(error) == "fournisseur non approuvé : empreinte différente":
            print("Fournisseur non approuvé : mettre à jour le Manager après revue de l'empreinte.", file=sys.stderr)
        else:
            print("Collecte impossible ou rapport invalide. Aucun succès présumé.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
