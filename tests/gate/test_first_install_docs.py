"""Docs for a first install: commands that work before the first tag, the profile before the first setup,
`ddev restart` after it, the doubled workbench import, a dependency's env in testbench.yaml, and the CI
Composer credential.

Requirements R4, R8 (the setup and its docs). Gaps rows 304, 306, 307, 308 and 309 (a package's first install;
orchestrator rulings on S12a, pending the owner). Contract: tests/S12a/CONTRACT.md, sections 2 to 6.

As in the other docs gates, a rule counts only when one paragraph, bullet or fenced-block line (one line of the
file) carries all of its operative words. Install blocks are the fenced `sh` blocks of README.md's
`### An app` and `### A Testbench package` sections that run `claude-skills:setup`.
"""
from __future__ import annotations

import re
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import GAP, PITFALL_REFS, assert_sourced, read  # noqa: E402

REPO = Path(__file__).resolve().parent.parent.parent
README = REPO / "README.md"
PROFILE_DOC = REPO / "docs/profile.md"
PACKAGE_AUTHORING = PITFALL_REFS / "package-authoring.md"

# `composer require --dev michtio/laravel-claude-skills` with whatever constraint follows the name (group 1).
REQUIRE = re.compile(r"""composer require --dev ["']?michtio/laravel-claude-skills([^\s"'`]*)""")
UNRELEASED_COMMAND = re.compile(r"""composer require --dev ["']?michtio/laravel-claude-skills:dev-develop["']?(?=[\s`]|$)""")


def level3(text: str, heading: str) -> str:
    """The body of a level-3 section whose heading starts with `heading`, up to the next level-2 or level-3 heading."""
    m = re.search(rf"^### {re.escape(heading)}[^\n]*\n(.*?)(?=^### |^## |\Z)", text, re.S | re.M)
    return m.group(1) if m else ""


def fenced(body: str, lang: str) -> list:
    """The fenced blocks of one language in a section, each as a list of its lines."""
    return [m.group(1).splitlines() for m in re.finditer(rf"^```{lang}\n(.*?)^```", body, re.S | re.M)]


def install_blocks(text: str) -> dict:
    """name -> lines of the README install blocks: the app's DDEV and host blocks and the package block."""
    blocks = {}
    for lines in fenced(level3(text, "An app"), "sh"):
        if any("claude-skills:setup" in line for line in lines):
            blocks["app on DDEV" if any(line.startswith("ddev ") for line in lines) else "app on the host"] = lines
    for lines in fenced(level3(text, "A Testbench package"), "sh"):
        if any("claude-skills:setup" in line for line in lines):
            blocks["package"] = lines
    return blocks


def first_index(lines: list, pattern: str):
    for index, line in enumerate(lines):
        if re.search(pattern, line):
            return index
    return None


def tagged() -> bool:
    """Whether this repository has a tag (a released version a plain require could resolve to)."""
    try:
        out = subprocess.run(["git", "tag", "--list"], cwd=REPO, capture_output=True, text=True, check=False).stdout
    except OSError:
        return False
    return out.strip() != ""


def doc_files() -> list:
    return [README, *sorted((REPO / "docs").rglob("*.md"))]


class RequireBeforeTheFirstTag(unittest.TestCase):
    """Row 304: every documented require of the pack resolves today."""

    def test_every_require_line_gives_a_constraint_that_resolves_before_the_first_tag(self):
        found = []
        for path in doc_files():
            for number, line in enumerate(read(path).splitlines(), 1):
                for m in REQUIRE.finditer(line):
                    found.append((path.relative_to(REPO), number, m.group(1)))
        self.assertTrue(found, "README.md and docs/ name no `composer require --dev michtio/laravel-claude-skills` line")
        if tagged():
            return  # after a tag a version constraint resolves too; the gate pins the time before it
        bad = [f"{path}:{number} (constraint {constraint or 'none'})" for path, number, constraint in found
               if constraint != ":dev-develop"]
        self.assertEqual(bad, [], "these require lines name no `:dev-develop` constraint, which fails before the "
                                  "first tag (no stable version): " + ", ".join(bad))

    def test_the_unreleased_section_gives_the_require_command_beside_the_json(self):
        body = level3(read(README), "Requiring the unreleased pack")
        self.assertTrue(body, "README.md has no `### Requiring the unreleased pack` section")
        self.assertTrue(any('"dev-develop"' in "\n".join(lines) for lines in fenced(body, "json")),
                        "the unreleased section lost its JSON block with dev-develop")
        self.assertTrue(any(UNRELEASED_COMMAND.search(line) for line in body.splitlines()),
                        'the unreleased section gives no `composer require --dev "michtio/laravel-claude-skills:dev-develop"` command')


class ProfileFirstAndDdevRestart(unittest.TestCase):
    """Row 306: the profile before the first setup, `ddev restart` after it."""

    def test_each_install_block_writes_the_profile_before_the_first_setup(self):
        blocks = install_blocks(read(README))
        self.assertEqual(sorted(blocks), ["app on DDEV", "app on the host", "package"],
                         "README.md lost one of its three install blocks")
        for name, lines in blocks.items():
            with self.subTest(block=name):
                setup = first_index(lines, r"claude-skills:setup")
                profile = first_index(lines, r"\.ai/skills-profile\.json")
                self.assertIsNotNone(profile, f"the {name} install block has no line about .ai/skills-profile.json")
                self.assertLess(profile, setup, f"the {name} install block mentions the profile only after the first setup")

    def test_each_ddev_install_block_runs_ddev_restart_after_the_first_setup(self):
        blocks = install_blocks(read(README))
        for name in ("app on DDEV", "package"):
            with self.subTest(block=name):
                lines = blocks.get(name, [])
                setup = first_index(lines, r"claude-skills:setup")
                check = first_index(lines, r"claude-skills:setup --check")
                restart = first_index(lines, r"\bddev restart\b")
                self.assertIsNotNone(setup, f"README.md has no {name} install block")
                self.assertIsNotNone(restart, f"the {name} install block has no `ddev restart` line")
                self.assertTrue(setup < restart < check,
                                f"the {name} install block's `ddev restart` is not between the first setup and `--check`")


class DoubledWorkbenchImport(unittest.TestCase):
    """Row 307: the README says to fix the import workbench:install writes."""

    def test_the_package_section_says_to_fix_the_doubled_workbench_import(self):
        body = level3(read(README), "A Testbench package")
        line = next((l for l in body.splitlines()
                     if "Workbench\\Workbench\\" in l and "Workbench\\Database\\" in l), None)
        self.assertIsNotNone(line, "README.md's package section has no line naming the doubled `Workbench\\Workbench\\` "
                                   "import and the `Workbench\\Database\\...` one it should be")


DEPENDENCY_ENV = (r"testbench\.yaml", r"`env:`|\benv:", r"\bdependenc(y|ies)\b", r"\bboot", r"\bown config")


class DependencyEnvInTestbenchYaml(unittest.TestCase):
    """Row 308: where a consumer package sets env for a dependency that validates at boot."""

    def test_a_dependency_that_validates_at_boot_gets_its_env_from_testbench_yaml(self):
        def match(text: str):
            return next((l for l in text.splitlines() if all(re.search(p, l, re.I) for p in DEPENDENCY_ENV)), None)

        in_pitfall = match(read(PACKAGE_AUTHORING))
        if in_pitfall is not None:
            self.assertRegex(read(PACKAGE_AUTHORING), GAP, "package-authoring.md carries the item but no Gap: line (R1)")
            assert_sourced(self, PACKAGE_AUTHORING, row=308)
            return
        self.assertIsNotNone(
            match(level3(read(README), "A Testbench package")),
            "neither package-authoring.md nor README.md's package section has a line saying a dependency that "
            "validates at boot gets its env from testbench.yaml `env:`, for keys the dependency's own config reads",
        )


class CiComposerAuthDocs(unittest.TestCase):
    """Row 309: docs/profile.md documents laravel.ci_composer_auth and the secret's JSON shape."""

    def test_the_options_table_lists_ci_composer_auth_with_default_false(self):
        lines = read(PROFILE_DOC).splitlines()
        index = next((i for i, l in enumerate(lines) if l.startswith("| `ci_composer_auth`")), None)
        self.assertIsNotNone(index, "docs/profile.md's Laravel options table has no `ci_composer_auth` row")
        line = lines[index]
        self.assertTrue(index > 0 and lines[index - 1].startswith("| `"),
                        "the ci_composer_auth row does not follow another option row, so it is outside the table")
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        self.assertGreaterEqual(len(cells), 3, "the ci_composer_auth row has fewer than three cells")
        self.assertEqual(cells[2], "`false`", "the ci_composer_auth row's default cell is not `false`")
        self.assertIn("COMPOSER_AUTH", line, "the ci_composer_auth row does not name the COMPOSER_AUTH secret")

    def test_the_composer_auth_secret_json_shape_is_documented(self):
        text = read(PROFILE_DOC)
        line = next((l for l in text.splitlines()
                     if "COMPOSER_AUTH" in l and re.search(r'\{\s*"(github-oauth|http-basic)"\s*:\s*\{', l)
                     and re.search(r"\bsecret\b", l, re.I)), None)
        self.assertIsNotNone(line, 'docs/profile.md has no line giving the COMPOSER_AUTH secret\'s JSON shape '
                                   '(`{"github-oauth": {...}}` or `{"http-basic": {...}}`)')


if __name__ == "__main__":
    unittest.main()
