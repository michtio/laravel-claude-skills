"""AC3 and AC4 (R3, R4), the text halves: the setup question `laravel-project-setup` asks, how it reaches the
profile, and the reference a build loads at its end (never at agent startup).

Contract: tests/gate/CONTRACT.md, section LL3.5. These are phrase pins on the files the session reads; the
deterministic parts (queue, post, profile write) are gated by the other LL3 tests.

Run: python3 -m unittest discover -s tests/gate -p 'test_ll3_setup_flow_and_reference.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ll3_support import AGENTS, ASK, PACK_REPO, REPO, SKILLS  # noqa: E402

SETUP_SKILL = SKILLS / "laravel-project-setup"
GATED_BUILD = SKILLS / "laravel-gated-build"
REFERENCE = GATED_BUILD / "references/pack-learnings.md"
QUESTION = "Report learnings to the pack? I'll ask before anything is posted. (Y/n)"


def read_tree(root: Path, skip: Path | None = None) -> str:
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted(root.rglob("*.md")) if p != skip)


class SetupQuestion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = read_tree(SETUP_SKILL)

    def test_the_question_is_asked_with_the_exact_text(self):
        self.assertIn(QUESTION, self.text)

    def test_yes_is_the_default(self):
        self.assertRegex(self.text, r"(?is)learnings.{0,300}default.{0,40}yes|default.{0,40}yes.{0,300}learnings")

    def test_the_answer_reaches_the_profile_through_the_setup_command_option(self):
        self.assertIn("--pack-learnings=report", self.text)
        self.assertIn("--pack-learnings=off", self.text)
        self.assertIn("pack_learnings", self.text)

    def test_a_non_interactive_run_writes_report(self):
        self.assertRegex(self.text, r"(?i)non-interactive[^\n]*(--pack-learnings=report|`report`)"
                                    r"|(--pack-learnings=report|`report`)[^\n]*non-interactive")

    def test_a_rerun_shows_the_current_value_instead_of_asking_again(self):
        self.assertRegex(self.text, r"(?is)rerun.{0,300}(current value|shows? the current)"
                                    r"|(current value|shows? the current).{0,300}rerun")

    def test_the_queue_is_named_with_its_gitignore_entry(self):
        self.assertIn(".ai/pack-learnings.jsonl", self.text)
        self.assertIn(".gitignore", self.text)

    def test_the_profile_docs_describe_the_key_and_the_option(self):
        docs = (REPO / "docs/profile.md").read_text(encoding="utf-8")
        self.assertIn("pack_learnings", docs)
        self.assertIn("--pack-learnings", docs)


class EndOfBuildReference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.exists = REFERENCE.is_file()
        cls.text = REFERENCE.read_text(encoding="utf-8") if cls.exists else ""
        cls.low = cls.text.lower()

    def pin(self, *alternatives: str):
        self.assertTrue(self.exists, f"{REFERENCE.relative_to(REPO)} is missing")
        self.assertTrue(any(a.lower() in self.low for a in alternatives), f"none of {alternatives} in the reference")

    def test_the_ask_text(self):
        self.pin(ASK)

    def test_open_issues_are_searched_first_and_a_match_gets_a_comment_or_reaction(self):
        self.pin("gh issue list", "gh search issues")
        self.pin("comment or reaction", "comment or a reaction")

    def test_the_full_text_is_shown_before_anything_is_posted(self):
        self.pin("full text")

    def test_posting_needs_a_yes_in_the_users_own_message(self):
        self.pin("yes in the user's own message", "yes from the user's own message")

    def test_it_runs_the_queue_script_for_the_preview_the_post_and_the_clear(self):
        self.pin("scripts/learnings.py")
        for word in ("render", "post", "--yes", "--comment"):
            self.pin(word)

    def test_the_prefilled_link_is_the_fallback_without_an_authenticated_gh(self):
        self.pin("issues/new?template=learning.yml")

    def test_never_sets_the_profile_value_to_off(self):
        self.assertTrue(self.exists, f"{REFERENCE.relative_to(REPO)} is missing")
        self.assertTrue(re.search(r"never[^\n]*pack_learnings[^\n]*off|never[^\n]*setting off|never[^\n]*`off`", self.low),
                        "'never' must set the profile value to off")

    def test_a_non_interactive_run_posts_nothing(self):
        self.assertTrue(self.exists, f"{REFERENCE.relative_to(REPO)} is missing")
        self.assertRegex(self.low, r"non-interactive[^\n]*(never|not|nothing)")

    def test_posted_entries_are_cleared_and_only_those(self):
        self.pin("clear")
        self.assertIn("posted", self.low)

    def test_the_report_shape_names_the_boost_version(self):
        self.pin("boost version")

    def test_the_pack_repository_is_named(self):
        self.pin(PACK_REPO)


class LoadedAtTheEndOfABuildNotAtStartup(unittest.TestCase):
    def test_the_gated_build_skill_or_its_references_point_at_the_reference(self):
        pointer = [p for p in sorted(GATED_BUILD.rglob("*.md")) if p != REFERENCE
                   and "pack-learnings.md" in p.read_text(encoding="utf-8")]
        self.assertTrue(pointer, "no file of laravel-gated-build points at references/pack-learnings.md")

    def test_no_agent_file_carries_the_ask_or_the_reference_text(self):
        agents = sorted(AGENTS.glob("*.md"))
        self.assertTrue(agents, "agents/ holds no file")
        for agent in agents:
            text = agent.read_text(encoding="utf-8").lower()
            self.assertNotIn(ASK.lower(), text, agent.name)
            self.assertNotIn("pack_learnings", text, agent.name)


if __name__ == "__main__":
    unittest.main()
