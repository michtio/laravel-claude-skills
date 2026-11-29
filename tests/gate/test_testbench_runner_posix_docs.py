"""Docs: the Testbench runner form `env APP_DEBUG=true ...` needs a POSIX shell; Windows hosts use WSL, Git Bash,
or set APP_DEBUG in the shell.

Requirements R4, R8. Gaps row 302 (orchestrator ruling on S11e, pending the owner: the host `.mcp.json` entry stays
`php` with an `env` map so it runs on Windows; the command-line form keeps the `env` prefix, which cmd and
PowerShell do not have). Contract: tests/S11e/CONTRACT.md, section 5.4.

As in the other docs gates, the rule counts only when one paragraph or bullet (one line of the file) carries all of
its operative words, in README.md and in docs/profile.md each.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
DOCS = {"README.md": REPO / "README.md", "docs/profile.md": REPO / "docs/profile.md"}

POSIX_NOTE = (
    r"env APP_DEBUG=true",
    r"POSIX shell",
    r"Windows",
    r"\bWSL\b",
    r"Git Bash",
    r"\bset\b[^.]*\bAPP_DEBUG\b[^.]*\bshell\b",
)


def posix_line(text: str):
    for line in text.splitlines():
        if all(re.search(p, line, re.I) for p in POSIX_NOTE):
            return line
    return None


class PosixShellNote(unittest.TestCase):
    def test_readme_and_profile_docs_say_the_env_prefix_needs_a_posix_shell(self):
        for name, path in DOCS.items():
            with self.subTest(doc=name):
                text = path.read_text(encoding="utf-8") if path.is_file() else ""
                self.assertIsNotNone(
                    posix_line(text),
                    f"{name} has no paragraph or bullet saying `env APP_DEBUG=true ...` needs a POSIX shell, "
                    "so Windows hosts use WSL, Git Bash, or set APP_DEBUG in the shell",
                )


if __name__ == "__main__":
    unittest.main()
