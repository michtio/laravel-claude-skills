"""AC15 (R16): the "just updated" message, once per version, from the installed CHANGELOG.md, with no request.

Contract: tests/gate/CONTRACT.md, section LL2: the last seen version is kept in
`${CLAUDE_PLUGIN_DATA}/installed-version` (line 1); a fresh install records and shows nothing; the message
is not suppressed by the update opt-outs; an unwritable data folder shows nothing and exits 0.

Run: python3 -m unittest discover -s tests/gate -p 'test_ll2_just_updated.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ll2_support import (HIGHLIGHT_NEW, HOOK_TIMEOUT, OPT_OUTS, OUTSIDE_CANARY, RELEASE_PAGE,  # noqa: E402
                         SPONSOR_LINKS, Plugin, ReleaseStub, changelog, strip_escapes)

INSTALLED, PREVIOUS = "1.1.0", "1.0.0"
UNREACHABLE = "http://127.0.0.1:9/none"
LARAVEL_RED = "255;45;32"


def updated(**extra):
    """Run the hook from a recorded older version against an unreachable server."""
    plugin = Plugin(INSTALLED)
    plugin.record(PREVIOUS)
    return plugin, plugin.run(url=UNREACHABLE, **extra)


class JustUpdated(unittest.TestCase):
    def test_a_recorded_version_below_the_installed_one_shows_the_message_with_no_request(self):
        stub = ReleaseStub(tag=f"v{INSTALLED}")
        self.addCleanup(stub.close)
        with Plugin(INSTALLED) as plugin:
            plugin.record(PREVIOUS)
            result = plugin.run(stub, DISABLE_AUTOUPDATER="1")
            self.assertEqual(result.code, 0, result.stderr)
            self.assertEqual(stub.count(), 0)
            text = result.text()
            self.assertIn(INSTALLED, text)
            self.assertIn(HIGHLIGHT_NEW, text)
            self.assertIn(f"{RELEASE_PAGE}{INSTALLED}", text)
            for link in SPONSOR_LINKS:
                self.assertIn(link, text)

    def test_the_message_does_not_depend_on_a_working_lookup(self):
        plugin, result = updated()
        with plugin:
            self.assertEqual(result.code, 0, result.stderr)
            self.assertIn(HIGHLIGHT_NEW, result.text())
            self.assertLess(result.elapsed, HOOK_TIMEOUT)

    def test_nothing_goes_to_claudes_context(self):
        plugin, result = updated()
        with plugin:
            message = result.message()
            self.assertEqual(sorted(message), ["systemMessage"])

    def test_only_the_installed_sections_highlights_are_shown(self):
        plugin, result = updated()
        with plugin:
            text = result.text()
            self.assertNotIn(OUTSIDE_CANARY, text)
            self.assertNotIn("Old release highlight", text)
            self.assertNotIn("nobody released yet", text)

    def test_a_changelog_section_without_a_block_shows_the_link_and_the_sponsorship_line(self):
        with Plugin(INSTALLED, changelog(INSTALLED, with_block=False)) as plugin:
            plugin.record(PREVIOUS)
            result = plugin.run(url=UNREACHABLE)
            text = result.text()
            self.assertIn(f"{RELEASE_PAGE}{INSTALLED}", text)
            self.assertIn(SPONSOR_LINKS[0], text)
            self.assertNotIn(OUTSIDE_CANARY, text)

    def test_the_message_shows_once_per_version(self):
        plugin, first = updated()
        with plugin:
            self.assertIn(INSTALLED, first.text())
            self.assertEqual(plugin.recorded(), INSTALLED)
            second = plugin.run(url=UNREACHABLE)
            self.assertEqual((second.code, second.stdout), (0, ""))

    def test_the_next_version_shows_it_again(self):
        plugin, first = updated()
        with plugin:
            plugin.set_version("1.3.0")
            (plugin.root / "CHANGELOG.md").write_text(changelog("1.3.0", ("New: A later highlight.",)), encoding="utf-8")
            again = plugin.run(url=UNREACHABLE)
            self.assertIn("A later highlight.", again.text())
            self.assertEqual(plugin.recorded(), "1.3.0")

    def test_the_update_opt_outs_do_not_suppress_it(self):
        for name in OPT_OUTS:
            plugin, result = updated(**{name: "1"})
            with plugin:
                self.assertIn(HIGHLIGHT_NEW, result.text(), name)

    def test_the_title_bar_uses_laravel_red_and_no_color_drops_it(self):
        plugin, colored = updated()
        with plugin:
            self.assertIn(LARAVEL_RED, colored.text())
        plugin, plain = updated(NO_COLOR="1")
        with plugin:
            self.assertNotIn("\x1b", plain.text())
            self.assertEqual(strip_escapes(colored.text()), plain.text())


class FreshInstall(unittest.TestCase):
    def test_no_recorded_version_shows_nothing_and_records_the_installed_one(self):
        stub = ReleaseStub(tag=f"v{INSTALLED}")
        self.addCleanup(stub.close)
        with Plugin(INSTALLED) as plugin:
            result = plugin.run(stub)
            self.assertEqual((result.code, result.stdout), (0, ""))
            self.assertEqual(plugin.recorded(), INSTALLED)

    def test_a_fresh_install_shows_the_message_on_no_later_start_either(self):
        with Plugin(INSTALLED) as plugin:
            plugin.run(url=UNREACHABLE)
            again = plugin.run(url=UNREACHABLE)
            self.assertEqual((again.code, again.stdout), (0, ""))


class UnwritableDataFolder(unittest.TestCase):
    def test_a_data_folder_that_cannot_be_created_shows_nothing_and_exits_zero(self):
        with Plugin(INSTALLED) as plugin:
            blocker = plugin.base / "blocker"
            blocker.write_text("a file", encoding="utf-8")
            result = plugin.run(url=UNREACHABLE, CLAUDE_PLUGIN_DATA=str(blocker / "data"))
            self.assertEqual((result.code, result.stdout), (0, ""))

    def test_a_record_that_cannot_be_kept_shows_nothing(self):
        with Plugin(INSTALLED) as plugin:
            plugin.record(PREVIOUS)
            record = plugin.data / "installed-version"
            record.unlink()
            record.mkdir()  # a directory where the record file belongs: it can neither be read nor replaced
            result = plugin.run(url=UNREACHABLE)
            self.assertEqual((result.code, result.stdout), (0, ""))


if __name__ == "__main__":
    unittest.main()
