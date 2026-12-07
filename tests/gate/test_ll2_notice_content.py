"""AC14 (R15): what the update notice shows the user and what Claude's context keeps.

Contract: tests/gate/CONTRACT.md, section LL2: highlights, the release link and the sponsorship line from the
same lookup; Claude's context holds the one version line only; framed layout, NO_COLOR honored.

Run: python3 -m unittest discover -s tests/gate -p 'test_ll2_notice_content.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ll2_support import (HIGHLIGHT_FIXED, HIGHLIGHT_NEW, OUTSIDE_CANARY, RELEASE_PAGE, SPONSOR_LINKS,  # noqa: E402
                         Plugin, ReleaseStub, release_body, strip_escapes)

OLD, LATEST = "1.1.0", "1.2.0"
CONTEXT = ("laravel-claude-skills 1.2.0 is available (installed: 1.1.0). Update with: "
           "claude plugin update laravel-claude-skills@laravel-claude-skills")


def notice(body: str, **extra):
    stub = ReleaseStub(tag=f"v{LATEST}", body=body)
    try:
        with Plugin(OLD) as plugin:
            return plugin.run(stub, **extra)
    finally:
        stub.close()


class WithHighlights(unittest.TestCase):
    def test_the_user_sees_the_highlights_the_link_and_the_sponsorship_line(self):
        result = notice(release_body(f"New: {HIGHLIGHT_NEW}", f"Fixed: {HIGHLIGHT_FIXED}"))
        self.assertEqual(result.code, 0, result.stderr)
        text = result.text()
        self.assertIn(HIGHLIGHT_NEW, text)
        self.assertIn(HIGHLIGHT_FIXED, text)
        self.assertIn(f"{RELEASE_PAGE}{LATEST}", text)
        for link in SPONSOR_LINKS:
            self.assertIn(link, text)

    def test_claude_gets_only_the_version_line(self):
        result = notice(release_body(f"New: {HIGHLIGHT_NEW}"))
        self.assertEqual(result.context(), CONTEXT)
        everything_for_claude = str(result.message()["hookSpecificOutput"])
        for text in (HIGHLIGHT_NEW, OUTSIDE_CANARY, "sponsors", "buymeacoffee", RELEASE_PAGE):
            self.assertNotIn(text, everything_for_claude)

    def test_only_the_highlights_block_of_the_release_body_is_shown(self):
        result = notice(release_body(f"New: {HIGHLIGHT_NEW}"))
        self.assertNotIn(OUTSIDE_CANARY, result.text())

    def test_the_highlights_drop_control_and_format_characters_of_the_release_body(self):
        bullets = [f"New: Bullet {n} stays." for n in range(1, 4)] + ["Fixed: Bullet \x1b[2J4‮ stays."]
        result = notice(release_body(*bullets), NO_COLOR="1")
        text = result.text()
        self.assertNotIn("\x1b", text)
        self.assertNotIn("‮", text)
        self.assertIn("Bullet 1 stays.", text)
        self.assertIn("Bullet 3 stays.", text)


class WithoutHighlights(unittest.TestCase):
    def test_without_a_block_the_user_sees_the_link_and_the_sponsorship_line(self):
        result = notice(release_body(canary=True))
        self.assertEqual(result.code, 0, result.stderr)
        text = result.text()
        self.assertIn(f"{RELEASE_PAGE}{LATEST}", text)
        for link in SPONSOR_LINKS:
            self.assertIn(link, text)
        self.assertNotIn(OUTSIDE_CANARY, text)
        self.assertEqual(result.context(), CONTEXT)

    def test_an_empty_release_body_still_shows_the_link_and_the_sponsorship_line(self):
        result = notice("")
        text = result.text()
        self.assertIn(f"{RELEASE_PAGE}{LATEST}", text)
        self.assertIn(SPONSOR_LINKS[0], text)
        self.assertEqual(result.context(), CONTEXT)


class Layout(unittest.TestCase):
    def test_the_message_is_framed_by_rules_of_one_width_and_starts_on_a_new_line(self):
        result = notice(release_body(f"New: {HIGHLIGHT_NEW}"), NO_COLOR="1")
        text = result.text()
        self.assertTrue(text.startswith("\n"), repr(text[:20]))
        rules = [ln for ln in text.splitlines() if ln and set(ln) == {"═"}]
        self.assertGreaterEqual(len(rules), 2)
        self.assertEqual(len({len(r) for r in rules}), 1, "rules of different widths")

    def test_no_color_drops_every_escape_and_color_keeps_them(self):
        body = release_body(f"New: {HIGHLIGHT_NEW}")
        plain = notice(body, NO_COLOR="1").text()
        colored = notice(body).text()
        self.assertNotIn("\x1b", plain)
        self.assertIn("\x1b[", colored)
        self.assertEqual(strip_escapes(colored), plain)


if __name__ == "__main__":
    unittest.main()
