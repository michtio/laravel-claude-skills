"""AC2, AC3 and AC5 (R2, R3, R5): the local learning queue, its scrubbing, its on/off setting and the report shape.

Contract: tests/gate/CONTRACT.md, section LL3.1 and LL3.2. Every project is a temporary directory; nothing is
posted and no network is used. The queue is `<project>/.ai/pack-learnings.jsonl`; the setting is
`laravel.pack_learnings` in `<project>/.ai/skills-profile.json`.

Run: python3 -m unittest discover -s tests/gate -p 'test_ll3_queue.py'
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ll3_support import FORMS, REPORT_HEADINGS, Project, output  # noqa: E402

GHP = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
SK = "sk-" + "proj1234567890abcdefghijklmnop"
HEX = "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b"
BEARER = "abc123.def456.ghi789"


class QueueTestCase(unittest.TestCase):
    def setUp(self):
        self.project = Project("report")
        self.addCleanup(self.project.cleanup)

    def queued(self, text: str) -> str:
        proc = self.project.add(text)
        self.assertEqual(proc.returncode, 0, output(proc))
        queue = self.project.queue_text()
        self.assertTrue(queue.strip(), "nothing was queued: " + output(proc))
        return queue


class ScrubbedBeforeItIsQueued(QueueTestCase):
    def test_a_learning_with_a_path_a_domain_an_email_and_a_token_keeps_none_of_them(self):
        queue = self.queued(
            "The skill misread /Users/jane/dev/acme/web/app/Models/Order.php on client-site.example.com, "
            f"asked jane.doe@client-corp.org and leaked {GHP} while the rule held")
        for needle in ("/Users/jane", "acme/web", "Order.php", "client-site", "example.com", "jane.doe",
                       "client-corp", GHP, "A1b2C3d4E5f6G7h8"):
            self.assertNotIn(needle, queue)
        self.assertIn("rule held", queue)

    def test_absolute_home_and_windows_paths_are_removed(self):
        queue = self.queued("Failed in /Users/jane/dev/acme/web/config/app.php and /home/bob/site/routes/web.php, "
                            "then ~/dev/acme/web/.env and C:\\Users\\jane\\acme\\web\\index.php today")
        for needle in ("/Users/jane", "/home/bob", "~/dev/acme", "C:\\\\Users", "C:\\Users", "acme/web", "jane"):
            self.assertNotIn(needle, queue)

    def test_a_domain_is_removed(self):
        queue = self.queued("The client-site.example.com host returned 500 for the asset URL")
        self.assertNotIn("client-site", queue)
        self.assertNotIn("example.com", queue)

    def test_an_email_address_is_removed(self):
        queue = self.queued("Contact jane.doe@client-corp.org about the policy rule")
        for needle in ("jane.doe", "client-corp", "@"):
            self.assertNotIn(needle, queue)

    def test_token_like_strings_are_removed(self):
        queue = self.queued(f"Token {GHP} and key {SK} and sha {HEX} and header Authorization: Bearer {BEARER} leaked")
        for needle in (GHP, SK, HEX, BEARER, "A1b2C3d4E5f6G7h8"):
            self.assertNotIn(needle, queue)

    def test_a_key_value_secret_in_an_env_style_line_is_removed(self):
        queue = self.queued("The skill echoed DB_PASSWORD=hunter2hunter2 and api_key: s3cr3tvalue99 back")
        for needle in ("hunter2hunter2", "s3cr3tvalue99"):
            self.assertNotIn(needle, queue)

    def test_a_pack_path_and_public_documentation_links_survive(self):
        queue = self.queued(
            "The rule in resources/boost/skills/laravel-pitfalls/SKILL.md is silent, see "
            "https://laravel.com/docs/12.x/queues and https://github.com/laravel/framework/blob/12.x/src/Illuminate/Bus/Batch.php")
        self.assertIn("resources/boost/skills/laravel-pitfalls/SKILL.md", queue)
        self.assertIn("laravel.com/docs/12.x/queues", queue)
        self.assertIn("github.com/laravel/framework/blob/12.x/src/Illuminate/Bus/Batch.php", queue)

    def test_a_link_to_another_github_repository_is_removed(self):
        queue = self.queued("see https://github.com/acme-agency/client-site/blob/main/app/Http/Kernel.php for it")
        self.assertNotIn("acme-agency", queue)
        self.assertNotIn("client-site", queue)


class QueueFile(QueueTestCase):
    def test_each_entry_is_one_json_line_with_an_id_and_the_text(self):
        self.queued("A plain learning about the queue rule on X")
        lines = [line for line in self.project.queue_text().splitlines() if line.strip()]
        self.assertEqual(len(lines), 1)
        entry = json.loads(lines[0])
        self.assertIsInstance(entry["id"], str)
        self.assertTrue(entry["id"])
        self.assertEqual(entry["text"], "A plain learning about the queue rule on X")

    def test_a_second_learning_is_appended_not_replacing_the_first(self):
        self.project.add("first learning about A")
        self.project.add("second learning about B")
        self.assertEqual([e["text"] for e in self.project.entries()],
                         ["first learning about A", "second learning about B"])

    def test_none_empty_and_blank_text_queue_nothing(self):
        for text in ("none", "None", "Learnings: none", "", "   "):
            proc = self.project.add(text)
            self.assertEqual(proc.returncode, 0, output(proc))
        self.assertEqual(self.project.entries(), [])

    def test_a_learnings_prefix_is_not_stored(self):
        self.project.add("Learnings: the gate writer missed a rule")
        self.assertEqual([e["text"] for e in self.project.entries()], ["the gate writer missed a rule"])

    def test_the_agent_name_is_recorded_when_given(self):
        self.project.add("a learning from the builder", agent="laravel-builder")
        self.assertEqual(self.project.entries()[0]["agent"], "laravel-builder")


class SettingDecidesWhetherAnythingIsQueued(unittest.TestCase):
    def test_off_in_the_profile_queues_nothing(self):
        with Project("off") as project:
            proc = project.add("a real learning about the rule on X")
            self.assertEqual(proc.returncode, 0, output(proc))
            self.assertEqual(project.entries(), [])
            self.assertEqual(project.queue_text().strip(), "")

    def test_report_in_the_profile_queues(self):
        with Project("report") as project:
            proc = project.add("a real learning about the rule on X")
            self.assertEqual(proc.returncode, 0, output(proc))
            self.assertEqual([e["text"] for e in project.entries()], ["a real learning about the rule on X"])

    def test_a_no_answer_turns_collecting_off_for_every_later_add(self):
        with Project("report") as project:
            project.add("collected while reporting was on")
            proc = project.learnings("setting", "off")
            self.assertEqual(proc.returncode, 0, output(proc))
            project.add("a later learning that must not be queued")
            self.assertEqual([e["text"] for e in project.entries()], ["collected while reporting was on"])

    def test_setting_prints_the_current_value(self):
        for value in ("report", "off"):
            with Project(value) as project:
                proc = project.learnings("setting")
                self.assertEqual(proc.returncode, 0, output(proc))
                self.assertEqual(proc.stdout.strip(), value)

    def test_setting_writes_the_value_under_laravel_and_keeps_every_other_key(self):
        with Project(None) as project:
            original = {"version": 1, "gate_tests": "locked", "future_key": {"a": [1, 2]},
                        "laravel": {"runner": "ddev", "ci": True, "pack_learnings": "report"}}
            project.write_profile(original)
            proc = project.learnings("setting", "off")
            self.assertEqual(proc.returncode, 0, output(proc))
            expected = json.loads(json.dumps(original))
            expected["laravel"]["pack_learnings"] = "off"
            self.assertEqual(project.profile(), expected)

    def test_setting_creates_a_valid_profile_when_there_is_none(self):
        with Project(None) as project:
            proc = project.learnings("setting", "off")
            self.assertEqual(proc.returncode, 0, output(proc))
            self.assertEqual(project.profile(), {"version": 1, "laravel": {"pack_learnings": "off"}})

    def test_setting_adds_the_laravel_object_to_a_profile_that_has_none(self):
        with Project(None) as project:
            project.write_profile({"version": 1, "gate_tests": "locked"})
            project.learnings("setting", "report")
            self.assertEqual(project.profile(), {"version": 1, "gate_tests": "locked",
                                                 "laravel": {"pack_learnings": "report"}})

    def test_setting_refuses_any_other_value_and_changes_nothing(self):
        with Project("report") as project:
            proc = project.learnings("setting", "off")
            self.assertEqual(proc.returncode, 0, output(proc))
            before = (project.dir / ".ai/skills-profile.json").read_bytes()
            for value in ("never", "maybe", "Report", ""):
                proc = project.learnings("setting", value)
                self.assertNotEqual(proc.returncode, 0, f"accepted {value!r}")
                self.assertIn("report", output(proc), "the refusal does not name the allowed values")
            self.assertEqual((project.dir / ".ai/skills-profile.json").read_bytes(), before)

    def test_setting_refuses_a_profile_that_is_not_valid_json_and_leaves_it_as_it_is(self):
        with Project(None) as project:
            project.write_profile("{ not json")
            proc = project.learnings("setting", "off")
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("skills-profile.json", output(proc), "the refusal does not name the profile")
            self.assertEqual((project.dir / ".ai/skills-profile.json").read_text(), "{ not json")


class ListAndClear(QueueTestCase):
    def test_list_prints_each_entry_and_a_count(self):
        self.project.add("first learning about A")
        self.project.add("second learning about B")
        proc = self.project.learnings("list")
        self.assertEqual(proc.returncode, 0, output(proc))
        self.assertIn("first learning about A", proc.stdout)
        self.assertIn("second learning about B", proc.stdout)
        self.assertIn("2 learning(s) queued", proc.stdout)

    def test_clear_with_ids_removes_only_those(self):
        self.project.add("first learning about A")
        self.project.add("second learning about B")
        first = self.project.entries()[0]["id"]
        proc = self.project.learnings("clear", first)
        self.assertEqual(proc.returncode, 0, output(proc))
        self.assertEqual([e["text"] for e in self.project.entries()], ["second learning about B"])

    def test_clear_without_ids_empties_the_queue(self):
        self.project.add("first learning about A")
        proc = self.project.learnings("clear")
        self.assertEqual(proc.returncode, 0, output(proc))
        self.assertEqual(self.project.entries(), [])
        self.assertIn("0 learning(s) queued", self.project.learnings("list").stdout)


class RenderedReportMatchesTheIssueForm(QueueTestCase):
    LOCK = {"packages": [{"name": "laravel/framework", "version": "v12.34.1"}],
            "packages-dev": [{"name": "laravel/boost", "version": "v2.5.3"}]}

    def render(self, *args) -> str:
        proc = self.project.learnings("render", *args)
        self.assertEqual(proc.returncode, 0, output(proc))
        return proc.stdout

    @staticmethod
    def headings(text: str) -> list:
        return re.findall(r"^#{1,6}\s+(.+?)\s*$", text, re.M)

    @staticmethod
    def labels(path: Path) -> list:
        return [m.group(1).strip().strip("\"'") for m in re.finditer(r"^\s*label:\s*(.+)$", path.read_text(), re.M)]

    def section(self, text: str, heading: str) -> str:
        match = re.search(r"^#{1,6}\s+" + re.escape(heading) + r"\s*\n(.*?)(?=^#{1,6}\s|\Z)", text, re.M | re.S)
        self.assertIsNotNone(match, f"heading {heading!r} missing:\n{text}")
        return match.group(1).strip()

    def test_every_heading_is_found_in_the_r5_order(self):
        self.project.add("The pitfalls skill is silent about the lock rule")
        text = self.render()
        self.assertEqual(self.headings(text), REPORT_HEADINGS)

    def test_the_issue_form_has_the_same_fields_in_the_same_order(self):
        form = FORMS / "learning.yml"
        self.assertTrue(form.is_file(), "the learning issue form is missing: .github/ISSUE_TEMPLATE/learning.yml")
        self.assertEqual(self.labels(form), REPORT_HEADINGS)
        self.project.add("The pitfalls skill is silent about the lock rule")
        self.assertEqual(self.headings(self.render()), self.labels(form))

    def test_the_learning_text_is_the_what_happened_section(self):
        self.project.add("The pitfalls skill is silent about the lock rule")
        self.assertIn("The pitfalls skill is silent about the lock rule",
                      self.section(self.render(), "What happened"))

    def test_the_agent_is_the_skill_or_agent_section_and_other_without_one(self):
        self.project.add("a learning from the builder", agent="laravel-builder")
        self.project.add("a learning with no known source")
        first, second = [e["id"] for e in self.project.entries()]
        self.assertEqual(self.section(self.render(first), "Skill or agent"), "laravel-builder")
        self.assertEqual(self.section(self.render(second), "Skill or agent"), "other")

    def test_the_laravel_and_boost_versions_come_from_the_project_composer_lock(self):
        (self.project.dir / "composer.lock").write_text(json.dumps(self.LOCK), encoding="utf-8")
        self.project.add("The pitfalls skill is silent about the lock rule")
        text = self.render()
        self.assertEqual(self.section(text, "Laravel version"), "12.34.1")
        self.assertEqual(self.section(text, "Boost version"), "2.5.3")

    def test_a_scrub_note_names_what_was_removed(self):
        self.project.add("It failed in /Users/jane/dev/acme/web/app/Models/Order.php today")
        note = self.section(self.render(), "Scrub note").lower()
        self.assertIn("path", note)

    def test_render_with_ids_prints_only_those_and_each_entry_has_a_title_line(self):
        self.project.add("first learning about A")
        self.project.add("second learning about B")
        first = self.project.entries()[0]["id"]
        text = self.render(first)
        self.assertIn("first learning about A", text)
        self.assertNotIn("second learning about B", text)
        titles = re.findall(r"^Title:\s*(.+)$", text, re.M)
        self.assertEqual(len(titles), 1)
        self.assertTrue(titles[0].startswith("[Learning] "))

    def test_render_of_an_empty_queue_succeeds_and_prints_no_headings(self):
        proc = self.project.learnings("render")
        self.assertEqual(proc.returncode, 0, output(proc))
        self.assertEqual(self.headings(proc.stdout), [])


if __name__ == "__main__":
    unittest.main()
