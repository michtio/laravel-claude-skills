#!/usr/bin/env bash
#
# Prepare a release: check the version's changelog section and every
# deterministic gate, stamp the changelog heading with today's date, and move
# every unbuilt Should requirement to ROADMAP.md with its issue.
#
#   bash scripts/release.sh <version> [--shoulds FILE] [--dry-run]
#   bash scripts/release.sh 1.0.0
#   bash scripts/release.sh 1.0.0 --shoulds /tmp/shoulds.txt --dry-run
#
# This script only edits files. It never commits, tags or pushes: review the
# diff, then commit, tag and push yourself. The release workflow
# (.github/workflows/release.yml) publishes the GitHub release from the tag.
#
# Order, each refusal before any edit, so a refusal leaves every file as it was:
#   1. the version is semver (MAJOR.MINOR.PATCH, optional -prerelease)  exit 64
#   2. a working python3                                                exit 69
#   3. the version's CHANGELOG.md section opens with a valid
#      `### Highlights` block (scripts/highlights_check.py --version)   exit 65
#   4. CHANGELOG.md has a `## <version>` heading (a 0.x version too)    exit 65
#   5. scripts/check.sh passes                                          exit 65
#   6. the unbuilt Shoulds are read and checked (scripts/release_shoulds.py):
#      an unreadable --shoulds file                                     exit 66
#      a malformed line (file and line number named), or a `#<n>`
#      back-link while origin is not a GitHub remote                    exit 65
# --shoulds without a file, an unknown option or a second version: exit 64.
# --dry-run stops after step 6: it prints the version and one
# `would move: <R id> | <title> | <issue url>` line per Should it would add,
# and changes no file. Otherwise:
#   - the `version` of .claude-plugin/plugin.json and of the
#     .claude-plugin/marketplace.json metadata and plugin entries is set
#     to <version>, only where the field already exists (Composer reads
#     the version from the git tag, so composer.json carries none);
#   - the `## <version>` heading of CHANGELOG.md becomes
#     `## <version> - YYYY-MM-DD` (today);
#   - each unbuilt Should becomes a row `| <R id> | <title> | <issue url> |
#     <version> |` under `## Unbuilt Shoulds` in ROADMAP.md (the section is
#     added at the end when missing, ROADMAP.md created when absent; every
#     earlier line stays). A Should whose issue url is already in ROADMAP.md is
#     skipped, so is a repeat. With no Shoulds, ROADMAP.md is left alone.
#
# Unbuilt Shoulds come from --shoulds FILE, one per line `R<n> | <title> |
# <issue url>` (blank and `#` lines ignored), or else from a scan of
# internal-docs/specs/*/prd.md: a requirement `- **R<n>** <text>` holding
# `(SHOULD)` and a back-link `(not built in <x>: #<n>)` or `(not built in <x>:
# <issue url>)`; `#<n>` resolves against the GitHub origin remote. A MUST, or a
# Should without a back-link, is not moved.
#
# Ported from craftcms-claude-skills (scripts/release.sh) and, for the Shoulds,
# from the team's release script. Requires bash and python3 (refused up front
# without a working python3). Proved by tests/gate/test_ll1_release_refusal.py
# and tests/gate/test_ll6_shoulds.py.

set -euo pipefail

usage() {
  echo "usage: bash scripts/release.sh <version> [--shoulds FILE] [--dry-run]   (e.g. 1.0.0)" >&2
  exit 64
}

VERSION=""
SHOULDS=""
DRY_RUN=0
while [ "$#" -gt 0 ]; do
  case "$1" in
    --shoulds)
      if [ "$#" -lt 2 ] || [ -z "$2" ]; then usage; fi
      SHOULDS="$2"
      shift 2
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    -*) usage ;;
    *)
      if [ -n "$VERSION" ]; then usage; fi
      VERSION="$1"
      shift
      ;;
  esac
done
if [ -z "$VERSION" ]; then usage; fi

if ! [[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+(-[A-Za-z0-9.-]+)?$ ]]; then
  echo "error: '$VERSION' is not a valid semver. Expected MAJOR.MINOR.PATCH or MAJOR.MINOR.PATCH-prerelease." >&2
  exit 64
fi

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# python3 runs the Highlights check and most of check.sh. Refuse up front, before
# any edit, so a missing interpreter is never reported as a bad block. On macOS,
# /usr/bin/python3 without the Command Line Tools is a stub that opens an install
# dialog: never run it.
PYTHON3="$(command -v python3 || true)"
if [ -n "$PYTHON3" ] && [ "$PYTHON3" = /usr/bin/python3 ] && [ "$(uname -s)" = Darwin ] \
    && ! xcode-select -p >/dev/null 2>&1; then
  PYTHON3=""
fi
if [ -z "$PYTHON3" ] || ! "$PYTHON3" -c 'import json, re, unicodedata' >/dev/null 2>&1; then
  echo "error: scripts/release.sh needs a working python3; install it (on macOS: xcode-select --install) and run it again." >&2
  exit 69
fi

CHANGELOG="$REPO_ROOT/CHANGELOG.md"

# The version's section must exist and open with a valid `### Highlights` block
# (the update notice and the release notes show it).
if ! "$PYTHON3" "$REPO_ROOT/scripts/highlights_check.py" --version "$VERSION" "$CHANGELOG"; then
  echo "error: CHANGELOG.md needs a '## $VERSION' section that opens with a valid '### Highlights' block (1 to 4 New:, Improved: or Fixed: bullets); see docs/contributing.md." >&2
  exit 65
fi

# The heading the stamp rewrites must exist (highlights_check.py passes a 0.x
# version without reading the file), with or without a CRLF line ending.
HEADING_AWK='function is_heading(line) { return index(line, "## " ver) == 1 && (length(line) == length("## " ver) || substr(line, length("## " ver) + 1, 1) ~ /[ \t\r]/) }'
if ! awk -v ver="$VERSION" "$HEADING_AWK"' is_heading($0) { found = 1 } END { exit !found }' "$CHANGELOG"; then
  echo "error: CHANGELOG.md has no '## $VERSION' heading to date." >&2
  exit 65
fi

echo "Running every deterministic gate (scripts/check.sh)"
if ! sh "$REPO_ROOT/scripts/check.sh"; then
  echo "error: fix the failing gates above before releasing." >&2
  exit 65
fi
echo

# The unbuilt Shoulds, read and checked before any edit. The new ROADMAP.md
# goes to a temporary file and is moved into place after the other edits.
ROADMAP_NEW="$(mktemp)"
tmp=""
trap 'rm -f "$ROADMAP_NEW" ${tmp:+"$tmp"}' EXIT
ORIGIN_URL="$(git -C "$REPO_ROOT" remote get-url origin 2>/dev/null || true)"
DRY_FLAG=()
if [ "$DRY_RUN" -eq 1 ]; then
  DRY_FLAG=(--dry-run)
  echo "Release $VERSION (dry run)"
else
  echo "Release $VERSION"
fi
SHOULDS_STATUS=0
"$PYTHON3" -I "$REPO_ROOT/scripts/release_shoulds.py" --root "$REPO_ROOT" --version "$VERSION" \
  --out "$ROADMAP_NEW" --shoulds "$SHOULDS" --origin "$ORIGIN_URL" ${DRY_FLAG[@]+"${DRY_FLAG[@]}"} || SHOULDS_STATUS=$?
if [ "$SHOULDS_STATUS" -ne 0 ]; then
  exit "$SHOULDS_STATUS"
fi

if [ "$DRY_RUN" -eq 1 ]; then
  echo "Dry run: no file was changed."
  exit 0
fi

TODAY="$(date +%Y-%m-%d)"

# Set the version where a manifest already carries one. A plugin.json version
# pins plugin users to it until the next release, so this script never adds the
# field on its own.
"$PYTHON3" - "$REPO_ROOT/.claude-plugin" "$VERSION" <<'PY'
import json
import sys
from pathlib import Path

root, version = Path(sys.argv[1]), sys.argv[2]


def bump(path, sites):
    if not path.is_file():
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    changed = []
    for site in sites:
        changed += site(data)
    if changed:
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        for name in changed:
            print(f"Set {path.name} {name} to {version}")


def top(data):
    if isinstance(data, dict) and "version" in data:
        data["version"] = version
        return ["version"]
    return []


def metadata(data):
    meta = data.get("metadata") if isinstance(data, dict) else None
    if isinstance(meta, dict) and "version" in meta:
        meta["version"] = version
        return ["metadata.version"]
    return []


def plugins(data):
    changed = []
    for i, entry in enumerate(data.get("plugins", []) if isinstance(data, dict) else []):
        if isinstance(entry, dict) and "version" in entry:
            entry["version"] = version
            changed.append(f"plugins[{i}].version")
    return changed


bump(root / "plugin.json", [top])
bump(root / "marketplace.json", [metadata, plugins])
PY

echo "Stamping the CHANGELOG.md heading for $VERSION with $TODAY"
tmp="$(mktemp)"
awk -v ver="$VERSION" -v today="$TODAY" "$HEADING_AWK"' !done && is_heading($0) { cr = ($0 ~ /\r$/) ? "\r" : ""; print "## " ver " - " today cr; done = 1; next } { print }' "$CHANGELOG" > "$tmp"
cat "$tmp" > "$CHANGELOG"

if [ -s "$ROADMAP_NEW" ]; then
  echo "Adding the unbuilt Shoulds above to ROADMAP.md"
  cat "$ROADMAP_NEW" > "$REPO_ROOT/ROADMAP.md"
fi

BRANCH="$(git -C "$REPO_ROOT" rev-parse --abbrev-ref HEAD 2>/dev/null || echo '<branch>')"

echo
echo "Done. Review the diff:"
echo "  git diff -- .claude-plugin/ CHANGELOG.md ROADMAP.md"
echo
echo "Then commit, tag and push (on branch ${BRANCH}):"
echo "  git add .claude-plugin/ CHANGELOG.md ROADMAP.md"
echo "  git commit -m 'chore(release): v$VERSION'"
echo "  git tag -a v$VERSION -m 'v$VERSION'"
echo "  git push origin ${BRANCH} v$VERSION"
