"""Compare the installed Apple Container CLI with a stable GitHub release."""
import json
import re
import sys


def version(value):
    match = re.fullmatch(r"v?(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})", value)
    if not match:
        raise ValueError("version stable non reconnue")
    return tuple(map(int, match.groups()))


def main():
    try:
        installed = version(sys.argv[1])
        release = json.load(sys.stdin)
        if release.get("draft") is not False or release.get("prerelease") is not False:
            raise ValueError("publication non stable")
        latest = version(release["tag_name"])
        print(".".join(map(str, latest)))
        print("newer" if latest > installed else "current" if latest == installed else "ahead")
    except (ValueError, KeyError, TypeError, AttributeError, IndexError):
        print("Publication stable ou version invalide.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
