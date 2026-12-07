"""Testing notes from a package's gate and build rounds: a composer script run as `ddev composer <script>` without a
tty drops the script's output when it fails, so the red reason and the `Tests:` line are lost; a locale criterion is
gated before any translation ships with marked lines registered under the target locale and a real send into the
`array` mailer; a "does not claim route name X" test registers the competing route after the package, since the
route collection keeps the first route of a name; Livewire's test harness runs a component without middleware, so
the request carries no session; and `route:list` in text form fails in a Testbench package without an App namespace.

Requirement R48 (AC85 to AC89); R1 and R2 for the notes (testing.md's Gap line, its `## testing` source section).
Gaps rows 400, 403, 404, 405, 406 and 409.
Contract: tests/S12k/CONTRACT.md, section 3.

Each note counts when one paragraph or bullet of laravel-pitfalls/references/testing.md carries it by its operative
words (the first such line in the file), the file keeps its Gap line, and its `## testing` section of the git-ignored
internal-docs/pitfall-sources.md cites the row (checked where internal-docs/ exists).

Run: python3 -m unittest discover -s tests/gate -p 'test_testing_notes_runner_output_locale_livewire_and_routes.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import note  # noqa: E402


class ComposerScriptOutputWithoutATty(unittest.TestCase):
    """R48, AC85 (row 400): `ddev composer <script>` without a tty drops a failing script's output."""

    def test_a_composer_scripts_test_output_is_captured_with_ddev_exec_composer(self):
        line = note(self, r"`?ddev composer\b", r"`?ddev exec composer\b", r"\b(tty|terminal)\b", row=400,
                    label="ddev composer <script> without a tty drops a failing script's output; capture it with "
                          "ddev exec composer <script>")
        self.assertRegex(line, r"(?i)\bfail", "the output is lost when the script fails")
        self.assertRegex(line, r"(?i)(\boutput\b|Tests:)", "the test output (the Tests: line) is what is lost")
        self.assertRegex(line, r"(?i)\bexit (code|status)\b", "both forms return the same exit code")


class LocaleBeforeTranslations(unittest.TestCase):
    """R48, AC86 (row 403): marked lines under the target locale plus a real send into the array mailer."""

    def test_a_locale_criterion_is_gated_with_marked_lines_and_a_real_send_into_the_array_mailer(self):
        line = note(self, r"addLines\(", r"\blocale\b", r"`?array`? mail", row=403,
                    label="gate a locale before its translations ship: register marked lines under the target locale "
                          "(Translator::addLines()) and send for real into the array mailer")
        self.assertRegex(line, r"(?i)\bmark", "each registered line carries a marker the assertion looks for")
        self.assertRegex(line, r"(?i)\bsubject\b", "the marker is asserted on the subject")
        self.assertRegex(line, r"(?i)\b(job|queue)", "a queued notification's job runs for real")
        self.assertRegex(line, r"(?i)\bnever\b.{0,40}Notification::fake\(\)|Notification::fake\(\).{0,60}\b(never|not)\b",
                         "never under Notification::fake(), which renders nothing")


class RouteNameClaims(unittest.TestCase):
    """R48, AC87 (rows 404, 406): the first route of a name wins, so the competitor registers after the package."""

    def test_a_does_not_claim_name_test_registers_the_competing_route_after_the_package(self):
        line = note(self, r"\bnames?\b", r"(refreshNameLookups|first route)", r"\bafter\b", row=406,
                    label="the route collection keeps the first route of a name, so a 'does not claim name X' test "
                          "registers the competing route after the package")
        self.assertRegex(line, r"(route:list --json|\bcount)", "or counts the routes named X")
        self.assertRegex(line, r"getByName\(", "getByName() alone answers the first route")


class LivewireTestsRunWithoutMiddleware(unittest.TestCase):
    """R48, AC88 (row 409): Livewire::test() runs without middleware, so the request carries no session."""

    def test_livewire_tests_run_without_middleware_so_the_request_has_no_session(self):
        line = note(self, r"Livewire::test\(", r"withoutMiddleware", r"\bsession\b", row=409,
                    label="Livewire::test() renders and calls through withoutMiddleware(), so request() carries no "
                          "session in the test while a real Livewire request runs the web group")
        self.assertRegex(line, r"hasSession\(\)", "code reached from a component checks hasSession() first")


class RouteListInATestbenchPackage(unittest.TestCase):
    """R48, AC89 (row 405): text-form route:list fails without an App namespace; --json works."""

    def test_route_list_in_a_testbench_package_uses_json(self):
        line = note(self, r"route:list", r"--json", r"\bnamespace\b", row=405,
                    label="route:list in text form fails in a Testbench package without an App namespace "
                          "(Unable to detect application namespace); use route:list --json")
        self.assertRegex(line, r"(?i)\btestbench\b", "it happens in a Testbench package")


if __name__ == "__main__":
    unittest.main()
