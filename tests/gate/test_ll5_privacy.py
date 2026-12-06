"""AC10 (R10, R11): `PRIVACY.md` names each data flow and the removal route, the README links it, and the GDPR
record gives a verdict for each article R11 lists.

Contract: tests/gate/CONTRACT.md, section LL5. The record is `internal-docs/gdpr-check.md`, git-ignored: the
record test runs wherever `internal-docs/` exists (the maintainer's checkout) and is absent in CI and public
clones, where the directory does not exist.

Run: python3 -m unittest discover -s tests/gate -p 'test_ll5_privacy.py'
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PRIVACY = REPO / "PRIVACY.md"
README = REPO / "README.md"
INTERNAL = REPO / "internal-docs"
GDPR = INTERNAL / "gdpr-check.md"
EM = chr(0x2014)

# The articles R11 lists, as the record's verdict lines name them: Art. 4 covers 4(1) and 4(11), Art. 5 covers
# 5(1)(b), (c) and (e), Art. 6 covers 6(1)(a), Art. 7 and Recital 32 are two lines.
ARTICLES = ["Art. 4", "Art. 5", "Art. 6", "Art. 7", "Recital 32", "Art. 12", "Art. 13", "Art. 17", "Art. 25"]


class PrivacyPage(unittest.TestCase):
    def setUp(self):
        self.assertTrue(PRIVACY.is_file(), "PRIVACY.md is missing")
        self.text = PRIVACY.read_text(encoding="utf-8")
        self.low = self.text.lower()

    def test_the_update_check_flow_names_the_github_api_and_that_no_user_or_project_data_goes(self):
        self.assertIn("update check", self.low)
        self.assertIn("api.github.com/repos/michtio/laravel-claude-skills/releases/latest", self.low)
        self.assertRegex(self.low, r"no user or project data")

    def test_the_composer_half_of_the_notice_is_a_local_read(self):
        self.assertIn("vendor/composer/installed.json", self.low)
        self.assertRegex(self.low, r"(local read|read locally|no (extra|further|additional) request)")

    def test_reports_are_sent_only_on_a_yes_publicly_under_the_users_own_account(self):
        self.assertIn("learning report", self.low)
        self.assertIn("your own github account", self.low)
        self.assertIn("public", self.low)
        self.assertIn("only after your explicit yes", self.low)
        self.assertIn("privacy statement", self.low)

    def test_a_no_answer_a_non_interactive_run_and_never_post_nothing(self):
        self.assertRegex(self.low, r"(?s)non-interactive.{0,80}posts? nothing|posts? nothing.{0,80}non-interactive")
        self.assertRegex(self.low, r"answering \"never\"|answer \"never\"|\"never\"")

    def test_reporting_is_switched_off_with_the_profile_value(self):
        self.assertIn("pack_learnings", self.text)
        self.assertIn(".ai/skills-profile.json", self.text)

    def test_the_local_queue_is_never_sent_without_a_yes_and_is_git_ignored(self):
        self.assertIn(".ai/pack-learnings.jsonl", self.text)
        self.assertIn("never sent", self.low)
        self.assertIn(".gitignore", self.text)

    def test_the_pack_has_no_telemetry(self):
        self.assertRegex(self.low, r"no telemetry|never sends usage data")

    def test_the_removal_route_has_its_own_heading_and_names_an_issue_or_the_maintainer(self):
        match = re.search(r"(?ims)^#{1,6}\s+removal\s*\n(.*?)(?=^#{1,6}\s|\Z)", self.text)
        self.assertIsNotNone(match, "PRIVACY.md has no Removal heading")
        section = match.group(1).lower()
        self.assertRegex(section, r"remov|delet")
        self.assertRegex(section, r"issue")
        self.assertIn("github.com/michtio", section)

    def test_the_text_holds_no_em_dash(self):
        self.assertNotIn(EM, self.text)


class ReadmeLinksIt(unittest.TestCase):
    def test_the_readme_links_privacy_md(self):
        text = README.read_text(encoding="utf-8")
        self.assertRegex(text, r"\]\((\./)?PRIVACY\.md(#[\w-]+)?\)")


@unittest.skipUnless(INTERNAL.is_dir(), "internal-docs/ is git-ignored and absent in CI and public clones")
class GdprRecord(unittest.TestCase):
    def setUp(self):
        self.assertTrue(GDPR.is_file(), "internal-docs/gdpr-check.md is missing")
        self.lines = GDPR.read_text(encoding="utf-8").splitlines()

    def verdict_lines(self, article: str) -> list:
        head = re.compile(r"^\s*[-*]\s+" + re.escape(article) + r"(?!\d)\s*:", re.I)
        return [line for line in self.lines if head.match(line)]

    def test_each_listed_article_has_exactly_one_verdict_line_that_says_pass_or_fail(self):
        for article in ARTICLES:
            hits = self.verdict_lines(article)
            self.assertEqual(len(hits), 1, f"{article} needs exactly one '- {article}: <verdict>' line, found {len(hits)}")
            self.assertRegex(hits[0].split(":", 1)[1], r"(?i)^\s*(pass|fail)\b", article)

    def test_the_record_names_the_regulation_the_date_and_the_flows_it_checked(self):
        text = "\n".join(self.lines)
        self.assertIn("2016/679", text)
        self.assertRegex(text, r"\d{4}-\d{2}-\d{2}")
        for flow in ("PRIVACY.md", "scripts/learnings.py", ".ai/pack-learnings.jsonl"):
            self.assertIn(flow, text)


if __name__ == "__main__":
    unittest.main()
