"""Shared paths and builders for the changelog, highlights, release and hand-back gate tests.

Contract: tests/gate/CONTRACT.md, section LL1. Standard library only.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "scripts"
HIGHLIGHTS_CHECK = SCRIPTS / "highlights_check.py"
HANDBACK_CHECK = SCRIPTS / "handback_check.py"
RELEASE_SH = SCRIPTS / "release.sh"
CHECK_SH = SCRIPTS / "check.sh"
CHANGELOG = REPO / "CHANGELOG.md"
BRIEF_DOC = REPO / "docs/brief-format.md"
WORKFLOWS = REPO / ".github/workflows"
FIXTURES = Path(__file__).resolve().parent / "fixtures/ll1"

EM = chr(0x2014)
EN = chr(0x2013)
S100 = "The update notice now lists the highlights of each new release and links to its whole release notes."
assert len(S100) == 100

VALID_BLOCK = [
    "New: The update notice shows what changed, with a link to the release.",
    "Improved: " + S100,
    'Fixed: The "just updated" message showed only once after each update.',
]
VALID_ENTRIES = "### Skills\n\n- Added a reference for building from a static prototype.\n\n"


def run(args: list, cwd=None, env=None, timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)


def run_python(script: Path, *args, cwd=None) -> subprocess.CompletedProcess:
    return run([sys.executable, str(script), *[str(a) for a in args]], cwd=cwd)


def output(proc: subprocess.CompletedProcess) -> str:
    return proc.stdout + proc.stderr


def highlights(lines: list) -> str:
    return "### Highlights\n\n" + "".join(f"- {line}\n" for line in lines) + "\n"


def section(version: str, block: list | None = VALID_BLOCK, entries: str = VALID_ENTRIES, dated: bool = True) -> str:
    """A released section; block None leaves the Highlights block out."""
    heading = f"## {version} - 2026-12-10" if dated else f"## {version}"
    return f"{heading}\n\n" + ("" if block is None else highlights(block)) + entries


def unreleased(entries: str = VALID_ENTRIES, heading: str = "## Unreleased") -> str:
    return f"{heading}\n\n{entries}"


def changelog(*sections: str) -> str:
    return "# Changelog\n\n" + "".join(sections)


def release_section(entry_lines: str, version: str = "1.0.0") -> str:
    """A released section with a valid block whose Skills domain holds entry_lines."""
    return section(version, entries="### Skills\n\n" + entry_lines + "\n")
