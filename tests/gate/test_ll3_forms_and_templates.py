"""AC6 (R6) and AC5 (R5, the form half): the issue forms list exactly the pack, `scripts/forms_check.py` fails
naming a skill or agent the forms miss, `scripts/check.sh` runs it, the PR template names what a pull request
needs, and `.github/` holds no em dash.

Contract: tests/gate/CONTRACT.md, section LL3.4. forms_check.py runs against temporary roots built from the
real pack's names, never against the checkout when it must fail.

Run: python3 -m unittest discover -s tests/gate -p 'test_ll3_forms_and_templates.py'
"""
from __future__ import annotations

import os
import re
import shlex
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ll3_support import (CHECK_SH, FORMS, FORMS_CHECK, GITHUB, REPO,  # noqa: E402
                         copy_pack_names, output, pack_names, run, write_form)

EM = chr(0x2014)


def skill_dropdowns(text: str) -> list:
    """The option list of each dropdown whose label mentions skill."""
    found = []
    for block in re.split(r"^\s*-\s+type:\s*", text, flags=re.M):
        if not block.startswith("dropdown"):
            continue
        label = re.search(r"label:\s*(.+)", block)
        if not label or "skill" not in label.group(1).lower():
            continue
        options, in_options = [], False
        for line in block.splitlines():
            if re.match(r"^\s*options:\s*$", line):
                in_options = True
            elif in_options:
                item = re.match(r"^\s*-\s+(.+?)\s*$", line)
                if not item:
                    break
                options.append(item.group(1).strip("\"'"))
        found.append(options)
    return found


def form_files() -> list:
    return sorted(p for p in FORMS.glob("*.yml") if p.name != "config.yml") if FORMS.is_dir() else []


def check(root: Path | None = None):
    args = [sys.executable, FORMS_CHECK]
    if root is not None:
        args += ["--root", root]
    return run(args, cwd=REPO)


class FormsListThePack(unittest.TestCase):
    def test_the_learning_form_exists_with_one_skill_and_agent_dropdown_listing_exactly_the_pack(self):
        form = FORMS / "learning.yml"
        self.assertTrue(form.is_file(), "the learning issue form is missing: .github/ISSUE_TEMPLATE/learning.yml")
        dropdowns = skill_dropdowns(form.read_text(encoding="utf-8"))
        self.assertEqual(len(dropdowns), 1)
        self.assertEqual(sorted(dropdowns[0]), sorted(pack_names()))
        self.assertEqual(len(dropdowns[0]), len(set(dropdowns[0])), "an entry is listed twice")

    def test_every_form_with_a_skill_dropdown_lists_exactly_the_pack(self):
        forms = form_files()
        self.assertIn("learning.yml", [p.name for p in forms])
        for form in forms:
            for options in skill_dropdowns(form.read_text(encoding="utf-8")):
                self.assertEqual(sorted(options), sorted(pack_names()), form.name)

    def test_the_check_passes_on_the_repository(self):
        proc = check()
        self.assertEqual(proc.returncode, 0, output(proc))


class FormsCheckOnTemporaryRoots(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def build(self) -> Path:
        copy_pack_names(self.root)
        return self.root

    def test_a_temporary_copy_of_the_pack_passes(self):
        proc = check(self.build())
        self.assertEqual(proc.returncode, 0, output(proc))

    def test_a_skill_added_without_updating_the_forms_fails_naming_it(self):
        root = self.build()
        (root / "resources/boost/skills/zz-new-skill").mkdir()
        proc = check(root)
        self.assertEqual(proc.returncode, 1, output(proc))
        self.assertIn("zz-new-skill", output(proc))

    def test_an_agent_added_without_updating_the_forms_fails_naming_it(self):
        root = self.build()
        (root / "agents/zz-new-agent.md").write_text("", encoding="utf-8")
        proc = check(root)
        self.assertEqual(proc.returncode, 1, output(proc))
        self.assertIn("zz-new-agent", output(proc))

    def test_a_skill_removed_from_the_pack_fails_naming_the_stale_entry(self):
        root = self.build()
        shutil.rmtree(root / "resources/boost/skills/laravel-pitfalls")
        proc = check(root)
        self.assertEqual(proc.returncode, 1, output(proc))
        self.assertIn("laravel-pitfalls", output(proc))

    def test_a_form_without_other_fails(self):
        root = self.build()
        form = root / ".github/ISSUE_TEMPLATE/learning.yml"
        form.write_text(re.sub(r"(?m)^\s*-\s+other\s*\n", "", form.read_text(encoding="utf-8")), encoding="utf-8")
        proc = check(root)
        self.assertEqual(proc.returncode, 1, output(proc))
        self.assertIn("other", output(proc))

    def test_a_duplicate_entry_fails(self):
        root = self.build()
        form = root / ".github/ISSUE_TEMPLATE/learning.yml"
        form.write_text(re.sub(r"(?m)^(\s*)-\s+other\s*$", r"\1- other\n\1- other", form.read_text(encoding="utf-8"), count=1),
                        encoding="utf-8")
        proc = check(root)
        self.assertEqual(proc.returncode, 1, output(proc))
        self.assertIn("duplicate", output(proc).lower())

    def test_another_form_with_a_stale_dropdown_fails_naming_the_form_and_the_entry(self):
        root = self.build()
        write_form(root / ".github/ISSUE_TEMPLATE/skill-improvement.yml", ["laravel-pitfalls", "other"])
        proc = check(root)
        self.assertEqual(proc.returncode, 1, output(proc))
        self.assertIn("skill-improvement.yml", output(proc))
        self.assertIn("laravel-package-verdicts", output(proc))

    def test_a_missing_learning_form_fails(self):
        root = self.build()
        (root / ".github/ISSUE_TEMPLATE/learning.yml").unlink()
        proc = check(root)
        self.assertEqual(proc.returncode, 1, output(proc))
        self.assertIn("learning.yml", output(proc))

    def test_a_root_with_no_issue_form_directory_is_a_layout_error(self):
        root = self.build()
        shutil.rmtree(root / ".github")
        proc = check(root)
        self.assertEqual(proc.returncode, 2, output(proc))
        self.assertIn("ISSUE_TEMPLATE", output(proc), "the message does not name the missing directory")


class CheckShRunsTheFormsCheck(unittest.TestCase):
    def wired(self) -> list:
        found = []
        for line in CHECK_SH.read_text(encoding="utf-8").splitlines():
            if "forms_check.py" not in line or not line.startswith(("gate", "must_fail")):
                continue
            tokens = shlex.split(line)
            found.append(("gate", None, tokens[2:]) if tokens[0] == "gate" else ("must_fail", tokens[2], tokens[3:]))
        return found

    def test_check_sh_has_a_gate_on_the_repository_and_a_self_test_on_a_bad_fixture(self):
        wired = self.wired()
        gates = [c for kind, _, c in wired if kind == "gate"]
        selftests = [c for kind, _, c in wired if kind == "must_fail"]
        self.assertTrue(any(c == ["python3", "scripts/forms_check.py"] for c in gates),
                        "scripts/check.sh has no gate line running: python3 scripts/forms_check.py")
        self.assertTrue(selftests, "scripts/check.sh has no must_fail self-test of scripts/forms_check.py")

    def test_each_wired_line_runs_as_written_with_the_exit_code_of_its_kind(self):
        wired = self.wired()
        self.assertTrue(wired, "scripts/check.sh has no line running scripts/forms_check.py")
        for kind, pattern, command in wired:
            with self.subTest(kind=kind, command=" ".join(command)):
                proc = run([sys.executable if command[0] == "python3" else command[0], *command[1:]], cwd=REPO)
                if kind == "gate":
                    self.assertEqual(proc.returncode, 0, output(proc))
                else:
                    self.assertEqual(proc.returncode, 1, output(proc))
                    self.assertIn(pattern, output(proc))

    def test_each_self_test_fixture_exists_in_the_repository(self):
        self.assertTrue(any(kind == "must_fail" for kind, _, _ in self.wired()),
                        "scripts/check.sh has no must_fail self-test of scripts/forms_check.py")
        for kind, _, command in self.wired():
            if kind != "must_fail":
                continue
            roots = [command[i + 1] for i, a in enumerate(command[:-1]) if a == "--root"]
            self.assertTrue(roots, "a self-test must name its fixture with --root")
            for root in roots:
                self.assertTrue((REPO / root).is_dir(), f"fixture {root} is missing")


class PullRequestTemplate(unittest.TestCase):
    def setUp(self):
        self.assertIn("pull_request_template.md", os.listdir(GITHUB) if GITHUB.is_dir() else [],
                      ".github/pull_request_template.md is missing")
        self.text = (GITHUB / "pull_request_template.md").read_text(encoding="utf-8")
        self.low = self.text.lower()

    def test_it_names_the_spec_the_slice_and_the_r_ids(self):
        self.assertIn("spec", self.low)
        self.assertIn("slice", self.low)
        self.assertRegex(self.text, r"\bR ids?\b|\bR\d")

    def test_it_names_the_gate_tests(self):
        self.assertIn("gate tests", self.low)

    def test_it_names_the_check_command(self):
        self.assertIn("sh scripts/check.sh", self.text)


class HouseRules(unittest.TestCase):
    def test_no_file_under_github_holds_an_em_dash(self):
        files = [p for p in GITHUB.rglob("*") if p.is_file()]
        self.assertTrue(files, ".github/ holds no file")
        self.assertIn("learning.yml", [p.name for p in files], "the learning issue form is missing")
        self.assertEqual([str(p.relative_to(REPO)) for p in files
                          if EM in p.read_text(encoding="utf-8", errors="replace")], [])


if __name__ == "__main__":
    unittest.main()
