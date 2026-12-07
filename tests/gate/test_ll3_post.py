"""AC4 (R4): the end-of-build report. `learnings.py post` shows what it would post, posts only on `--yes`,
files an issue per learning or comments on a named matching issue, clears what was posted, and `setting off`
is what "never" does.

Contract: tests/gate/CONTRACT.md, section LL3.3. `gh` is a stub on PATH that logs its calls (tests/gate/ll3_support.py,
GhStub); no test reaches the network. The session's judgement (which open issue matches a learning) is outside
the script: the match is given as `--comment ID=NUMBER`.

Run: python3 -m unittest discover -s tests/gate -p 'test_ll3_post.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ll3_support import PACK_REPO, REPORT_HEADINGS, GhStub, Project, output  # noqa: E402

LEARNINGS_TEXT = ["The gate writer missed the lock rule on batches",
                  "The planner skipped the queue retry rule",
                  "The builder repeated an old finding about sessions"]
MATCHED_ISSUE = "57"
PREFILLED_LINK = f"https://github.com/{PACK_REPO}/issues/new?template=learning.yml"


def squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


class PostTestCase(unittest.TestCase):
    def setUp(self):
        self.project = Project("report")
        self.gh = GhStub()
        self.addCleanup(self.project.cleanup)
        self.addCleanup(self.gh.cleanup)
        for text in LEARNINGS_TEXT:
            self.project.add(text)
        self.ids = [e["id"] for e in self.project.entries()]
        self.assertEqual(len(self.ids), 3)

    def post(self, *args, gh: GhStub | None = None):
        # Amended (LL3 review, R4; decisions log 2026-12-07): `--yes` posts only with `--confirm` and the digest
        # the preview printed for the same arguments, so each post here first takes the preview's digest, as
        # the session does after the person's yes. A refused preview yields no digest and the call goes as is.
        env = (gh or self.gh).env()
        if "--yes" in args and "--confirm" not in args:
            preview = self.project.learnings("post", *[a for a in args if a != "--yes"], env=env)
            m = re.search(r"(?m)^Digest: ([0-9a-f]+)$", preview.stdout)
            if m:
                args = (*args, "--confirm", m.group(1))
        return self.project.learnings("post", *args, env=env)

    def post_all_with_one_match(self, *extra):
        return self.post("--yes", "--comment", f"{self.ids[2]}={MATCHED_ISSUE}", *extra)

    def render(self, entry_id: str) -> str:
        return self.project.learnings("render", entry_id).stdout


class AYesPostsTwoIssuesAndOneComment(PostTestCase):
    def test_two_issues_and_one_comment_are_posted_to_the_pack_repository(self):
        proc = self.post_all_with_one_match()
        self.assertEqual(proc.returncode, 0, output(proc))
        self.assertEqual(len(self.gh.posts("create")), 2, self.gh.calls())
        self.assertEqual(len(self.gh.posts("comment")), 1, self.gh.calls())
        for call in self.gh.posts("create") + self.gh.posts("comment"):
            self.assertEqual(call["repo"], PACK_REPO)

    def test_the_comment_goes_to_the_named_issue_and_carries_the_learning(self):
        self.post_all_with_one_match()
        comment = self.gh.posts("comment")[0]
        self.assertEqual(comment["number"], MATCHED_ISSUE)
        self.assertIn(LEARNINGS_TEXT[2], comment["body"])

    def test_each_issue_has_the_rendered_title_and_the_rendered_body(self):
        shown = {entry_id: self.render(entry_id) for entry_id in self.ids[:2]}
        self.post_all_with_one_match()
        created = self.gh.posts("create")
        self.assertEqual(len(created), 2)
        for call, entry_id in zip(created, self.ids[:2]):
            rendered = shown[entry_id]
            self.assertIn("Title:", rendered)
            self.assertEqual(call["title"], re.search(r"^Title:\s*(.+)$", rendered, re.M).group(1).strip())
            for heading in REPORT_HEADINGS:
                self.assertRegex(call["body"], r"(?m)^#{1,6}\s+" + re.escape(heading) + r"\s*$")
            wanted = [line.strip() for line in rendered.splitlines()
                      if line.strip() and not line.startswith(("Title:", "<!--"))]
            posted = [line.strip() for line in call["body"].splitlines() if line.strip()]
            self.assertEqual(posted, wanted)

    def test_the_text_shown_without_yes_is_the_text_posted_with_it(self):
        shown = self.post("--comment", f"{self.ids[2]}={MATCHED_ISSUE}")
        posted_text = squash(shown.stdout)
        self.post_all_with_one_match()
        for call in self.gh.posts("create") + self.gh.posts("comment"):
            self.assertIn(squash(call["body"]), posted_text)
        for call in self.gh.posts("create"):
            self.assertIn(call["title"], shown.stdout)

    def test_posted_entries_leave_the_queue_and_the_queue_is_empty_after_all_three(self):
        proc = self.post_all_with_one_match()
        self.assertEqual(proc.returncode, 0, output(proc))
        self.assertEqual(self.project.entries(), [])
        self.assertIn("0 learning(s) queued", self.project.learnings("list").stdout)

    def test_naming_ids_posts_only_those_entries(self):
        proc = self.post("--yes", self.ids[0])
        self.assertEqual(proc.returncode, 0, output(proc))
        self.assertEqual(len(self.gh.posts("create")), 1)
        self.assertEqual([e["id"] for e in self.project.entries()], self.ids[1:])

    def test_a_failed_post_keeps_its_entry_and_clears_the_posted_one(self):
        gh = GhStub(fail_creates=(2,))
        self.addCleanup(gh.cleanup)
        proc = self.post("--yes", self.ids[0], self.ids[1], gh=gh)
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(len(gh.posts("create")), 2, gh.calls())
        self.assertEqual([e["id"] for e in self.project.entries()], [self.ids[1], self.ids[2]])


class NothingIsPostedWithoutAYes(PostTestCase):
    def assert_nothing_posted(self, proc):
        self.assertEqual(self.gh.posts("create"), [], self.gh.calls())
        self.assertEqual(self.gh.posts("comment"), [], self.gh.calls())
        self.assertEqual([e["id"] for e in self.project.entries()], self.ids)

    def test_no_answer_posts_nothing_shows_the_text_and_exits_2(self):
        proc = self.post("--comment", f"{self.ids[2]}={MATCHED_ISSUE}")
        self.assertEqual(proc.returncode, 2, output(proc))
        self.assert_nothing_posted(proc)
        for text in LEARNINGS_TEXT:
            self.assertIn(text, proc.stdout)

    def test_a_non_interactive_run_with_no_arguments_posts_nothing(self):
        proc = self.post()
        self.assertEqual(proc.returncode, 2, output(proc))
        self.assert_nothing_posted(proc)

    def test_a_yes_does_nothing_while_the_setting_is_off(self):
        self.project.learnings("setting", "off")
        proc = self.post("--yes")
        self.assertNotEqual(proc.returncode, 0, output(proc))
        self.assert_nothing_posted(proc)

    def test_a_yes_for_a_comment_on_an_id_that_is_not_queued_posts_nothing(self):
        proc = self.post("--yes", "--comment", f"deadbeef={MATCHED_ISSUE}")
        self.assertNotEqual(proc.returncode, 0, output(proc))
        self.assert_nothing_posted(proc)

    def test_without_an_authenticated_gh_a_prefilled_link_is_printed_and_nothing_is_posted(self):
        gh = GhStub(unauthenticated=True)
        self.addCleanup(gh.cleanup)
        proc = self.post("--yes", self.ids[0], gh=gh)
        self.assertEqual(gh.posts("create"), [], gh.calls())
        self.assertEqual(gh.posts("comment"), [], gh.calls())
        self.assertIn(PREFILLED_LINK, proc.stdout)


class NeverTurnsReportingOff(PostTestCase):
    def test_never_sets_the_profile_value_to_off_and_nothing_more_is_queued(self):
        proc = self.project.learnings("setting", "off")
        self.assertEqual(proc.returncode, 0, output(proc))
        self.assertEqual(self.project.profile()["laravel"]["pack_learnings"], "off")
        self.project.add("a learning after the never")
        self.assertEqual([e["id"] for e in self.project.entries()], self.ids)


if __name__ == "__main__":
    unittest.main()
