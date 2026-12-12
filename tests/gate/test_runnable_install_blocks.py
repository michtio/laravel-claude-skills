"""Install blocks that run end to end as written on a fresh project: the VCS repository command before the
require, `--yes` on every applying setup line, and the doubled workbench import fixed by a line in the package
block.

Requirements R4, R8 (the setup and its docs). Gaps row 311 (a package's S12 scaffold; orchestrator ruling on S12b,
pending the owner). Contract: tests/S12b/CONTRACT.md, sections 2 to 4.

The install blocks are the ones tests/gate/test_first_install_docs.py reads: the fenced `sh` blocks of
README.md's `### An app` and `### A Testbench package` sections that run `claude-skills:setup` (the app's DDEV
block, the app's host block, the package block). The workbench line is also run, as written through DDEV and
in its host form, against the two files `workbench:install --devtool` writes (`WorkbenchImportLineRuns`).
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
import unittest
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_first_install_docs as first  # noqa: E402  (a module import: its test classes are not collected twice)
from skill_content import read  # noqa: E402

README = first.README
REPO = first.REPO

PACK_URL = "https://github.com/michtio/laravel-claude-skills"
# `composer config repositories.<name> vcs <url>` or `composer config repositories.<name> '{"type": "vcs", "url": "<url>"}'`.
VCS_ARGS = (rf"""repositories\.[\w.-]+\s+(vcs\s+["']?{re.escape(PACK_URL)}["']?"""
            rf"""|'\{{\s*"type"\s*:\s*"vcs"\s*,\s*"url"\s*:\s*"{re.escape(PACK_URL)}"\s*\}}')""")
VCS_DDEV = re.compile(rf"^ddev composer config {VCS_ARGS}(\s|$)")
VCS_HOST = re.compile(rf"^composer config {VCS_ARGS}(\s|$)")
REQUIRE_LINE = r"composer require --dev"


def blocks() -> dict:
    return first.install_blocks(read(README))


class VcsRepositoryBeforeTheRequire(unittest.TestCase):
    """Row 311 (3): the block adds the VCS repository itself, before it requires the pack."""

    def test_each_install_block_adds_the_vcs_repository_before_the_require_line(self):
        found = blocks()
        self.assertEqual(sorted(found), ["app on DDEV", "app on the host", "package"],
                         "README.md lost one of its three install blocks")
        if first.tagged():
            return  # after the first tag the pack resolves from Packagist and the README drops the repository block
        for name, lines in found.items():
            with self.subTest(block=name):
                pattern = VCS_HOST if name == "app on the host" else VCS_DDEV
                form = "composer config" if name == "app on the host" else "ddev composer config"
                vcs = next((i for i, line in enumerate(lines) if pattern.search(line)), None)
                require = first.first_index(lines, REQUIRE_LINE)
                self.assertIsNotNone(vcs, f"the {name} install block has no `{form} repositories.<name> vcs {PACK_URL}` "
                                          "line, so its require fails on a fresh project")
                self.assertIsNotNone(require, f"the {name} install block has no `composer require --dev` line")
                self.assertLess(vcs, require, f"the {name} install block adds the VCS repository only after the require")


class SetupLinesCarryYes(unittest.TestCase):
    """Row 311 (1): the blocks run unattended, so every setup line that applies carries `--yes`."""

    def test_every_applying_setup_line_carries_yes(self):
        for name, lines in blocks().items():
            applying = [line for line in lines if "claude-skills:setup" in line and not re.search(r"\s--check\b", line)]
            with self.subTest(block=name):
                self.assertGreaterEqual(len(applying), 2, f"the {name} install block lost one of its two setup runs")
                bad = [line for line in applying if not re.search(r"\s--yes(\s|$)", line)]
                self.assertEqual(bad, [], f"these setup lines in the {name} install block apply without `--yes`, so the "
                                          "block exits 2 from an agent shell: " + " | ".join(bad))

    def test_the_install_section_no_longer_tells_the_reader_to_add_yes(self):
        body = re.search(r"^## Install\n(.*?)(?=^## |\Z)", read(README), re.S | re.M)
        self.assertIsNotNone(body, "README.md has no `## Install` section")
        stale = [line for line in body.group(1).splitlines() if re.search(r"\badd `--yes`", line)]
        self.assertEqual(stale, [], "the Install section still tells the reader to add `--yes`, which the blocks now "
                                    "carry: " + " | ".join(line[:120] for line in stale))


class WorkbenchImportLineInThePackageBlock(unittest.TestCase):
    """Row 311 (2): the doubled workbench import is fixed by a line of the package block, before its `--check`."""

    def test_the_package_block_fixes_both_workbench_imports_before_the_final_check(self):
        lines = blocks().get("package", [])
        self.assertTrue(lines, "README.md has no package install block")
        index = next((i for i, line in enumerate(lines)
                      if "workbench/app/Models/User.php" in line
                      and "workbench/database/seeders/DatabaseSeeder.php" in line
                      and re.search(r"Workbench\\+Workbench", line)), None)
        self.assertIsNotNone(index, "the package install block has no line that rewrites the doubled "
                                    "`Workbench\\Workbench\\` import in workbench/app/Models/User.php and "
                                    "workbench/database/seeders/DatabaseSeeder.php")
        self.assertTrue(lines[index].startswith("ddev exec "),
                        "the workbench import line does not start with `ddev exec ` like the rest of the block")
        install = first.first_index(lines, r"workbench:install")
        checks = [i for i, line in enumerate(lines) if re.search(r"claude-skills:setup\s.*--check\b", line)]
        self.assertIsNotNone(install, "the package install block lost its `workbench:install` line")
        self.assertTrue(checks, "the package install block lost its `claude-skills:setup --check` line")
        self.assertTrue(install < index < checks[-1],
                        "the workbench import line is not between `workbench:install` and the final `--check`")


def workbench_line() -> str:
    """The package block's line naming both workbench files, or ""."""
    return next((line for line in blocks().get("package", [])
                 if WORKBENCH_USER in line and WORKBENCH_SEEDER in line), "")


WORKBENCH_USER = "workbench/app/Models/User.php"
WORKBENCH_SEEDER = "workbench/database/seeders/DatabaseSeeder.php"


def workbench_files(factory_namespace: str) -> dict:
    """The two files as `workbench:install --basic --devtool` writes them, with the given factory namespace."""
    return {
        WORKBENCH_USER: (
            "<?php\n\nnamespace Workbench\\App\\Models;\n\n"
            f"use {factory_namespace}\\UserFactory;\n"
            "use Illuminate\\Database\\Eloquent\\Factories\\HasFactory;\n"
            "use Illuminate\\Foundation\\Auth\\User as Authenticatable;\n\n"
            "class User extends Authenticatable\n{\n    /** @use HasFactory<UserFactory> */\n    use HasFactory;\n}\n"
        ),
        WORKBENCH_SEEDER: (
            "<?php\n\nnamespace Workbench\\Database\\Seeders;\n\n"
            f"use {factory_namespace}\\UserFactory;\n"
            "use Illuminate\\Database\\Seeder;\n\n"
            "class DatabaseSeeder extends Seeder\n{\n    public function run(): void\n    {\n"
            "        UserFactory::new()->create();\n    }\n}\n"
        ),
    }


DOUBLED = "Workbench\\Workbench\\Database\\Factories"
FIXED = "Workbench\\Database\\Factories"


class WorkbenchImportLineRuns(unittest.TestCase):
    """Row 311 (2), proven by running the line: it fixes both imports, changes nothing else, and is idempotent.

    Two forms: as written (through DDEV, `--dir` added after `ddev exec` so it runs from a package root made
    under the repo, which DDEV mounts at /var/www/html), and the host form the README's prose gives (the
    `ddev exec ` prefix dropped, and a `--raw -- ` that follows it), run by this host's `sh`.
    """

    def project(self) -> Path:
        root = REPO / (".s12b-workbench-" + uuid.uuid4().hex[:8])
        self.addCleanup(shutil.rmtree, root, True)
        for path, content in workbench_files(DOUBLED).items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(content, encoding="utf-8")
        return root

    def assert_fixes(self, command: str, cwd: Path, root: Path) -> None:
        first_run = subprocess.run(["sh", "-c", command], cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        self.assertEqual(first_run.returncode, 0, f"`{command}` exited {first_run.returncode}: "
                                                  f"{(first_run.stdout + first_run.stderr).strip()[-400:]}")
        after = {path: (root / path).read_text(encoding="utf-8") for path in workbench_files(FIXED)}
        self.assertEqual(after, workbench_files(FIXED),
                         f"`{command}` did not turn the doubled import into `use {FIXED}\\UserFactory;` in both files, "
                         "with every other line unchanged")
        again = subprocess.run(["sh", "-c", command], cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        self.assertEqual(again.returncode, 0, f"a second run of `{command}` exited {again.returncode}")
        self.assertEqual({path: (root / path).read_text(encoding="utf-8") for path in after}, after,
                         f"a second run of `{command}` changed the fixed files")

    @unittest.skipUnless(shutil.which("ddev"), "needs ddev (the package block runs through ddev exec)")
    def test_the_line_as_written_fixes_both_imports_through_ddev(self):
        line = workbench_line()
        self.assertTrue(line.startswith("ddev exec "),
                        "the package install block has no `ddev exec ` line naming both workbench files")
        root = self.project()
        command = f"ddev exec --dir /var/www/html/{root.name} " + line[len("ddev exec "):]
        self.assert_fixes(command, REPO, root)

    def test_the_host_form_of_the_line_fixes_both_imports(self):
        line = workbench_line()
        self.assertTrue(line.startswith("ddev exec "),
                        "the package install block has no `ddev exec ` line naming both workbench files")
        command = re.sub(r"^--raw\s+--\s+", "", line[len("ddev exec "):])
        root = self.project()
        self.assert_fixes(command, root, root)


if __name__ == "__main__":
    unittest.main()
