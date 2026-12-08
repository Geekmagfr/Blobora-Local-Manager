#!/usr/bin/env python3
"""Vérifie les liens Markdown relatifs des fichiers modifiés (stdlib uniquement)."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

LINK = re.compile(r"!?(?:\[[^\]]*\])\((<[^>]+>|[^)]+)\)")
FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")

def changed_markdown(base: str, head: str) -> list[Path]:
    if not base or not head or set(base) == {"0"}:
        raw = subprocess.check_output(["git", "ls-files"], text=True)
    else:
        raw = subprocess.check_output(["git", "diff", "--name-only", base, head], text=True)
    return [Path(line) for line in raw.splitlines()
            if line.lower().endswith(".md") and Path(line).is_file()]

def check(path: Path) -> list[str]:
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")
    lines: list[str] = []
    fence_char = None
    fence_size = 0
    for number, line in enumerate(text.splitlines(), 1):
        marker = FENCE.match(line)
        if marker:
            token = marker.group(1)
            if fence_char is None:
                fence_char, fence_size = token[0], len(token)
            elif token[0] == fence_char and len(token) >= fence_size:
                fence_char = None
            continue
        if fence_char is None:
            lines.append(line)
    if fence_char is not None:
        errors.append(f"{path}: bloc de code clôturé manquant")
    for number, line in enumerate(lines, 1):
        for match in LINK.finditer(line):
            target = match.group(1).strip()
            if target.startswith("<") and target.endswith(">"):
                target = target[1:-1]
            else:
                target = target.split(maxsplit=1)[0] if target else ""
            if not target or target.startswith("#"):
                continue
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc:
                continue
            destination = unquote(parsed.path)
            if not destination:
                continue
            resolved = (path.parent / destination).resolve()
            if not resolved.exists():
                errors.append(f"{path}:{number}: cible Markdown introuvable : {destination}")
    return errors

def main() -> int:
    if len(sys.argv) != 3:
        print("Usage: check_markdown_links.py BASE_SHA HEAD_SHA", file=sys.stderr)
        return 2
    files = changed_markdown(sys.argv[1], sys.argv[2])
    errors = [error for path in files for error in check(path)]
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Documentation vérifiée : {len(files)} fichier(s) Markdown modifié(s).")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
