"""Pitfalls and testing notes from a package's first build: an environment criterion in a fresh application, the app key
for web routes, an inline @var in an invalid-input test, publishing through the Testbench CLI, config handed to
another package, class components, and the setup's PHPStan docs.

Requirements R1, R2 (pitfalls and notes), R8 (setup docs). Gaps rows 312 (the restore list), 314 (the docs half),
319 (b), 323, 324, 325, 328, 330 and 331.
Contract: tests/S12c/CONTRACT.md, section 4.

A pitfall counts only when one line of a laravel-pitfalls reference carries it, the reference has its Gap line and
its section in the git-ignored internal-docs/pitfall-sources.md cites the row (checked where internal-docs/ exists).
A testing note lives in laravel-pitfalls/references/testing.md, under the same rules.

Run: python3 -m unittest discover -s tests/gate -p 'test_package_config_and_component_notes.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import REPO, line_in, note, pitfall, read, section  # noqa: E402


class TestingNotes(unittest.TestCase):
    def test_an_environment_criterion_uses_a_fresh_application_with_the_full_restore_list(self):
        # Row 312: the helper and its restore list, in one bullet
        note(self, r"Application::create", r"finally", r"\$_ENV", r"\$_SERVER", r"Env::enablePutenv\(\)",
             r"Container::setInstance\(", r"Facade::clearResolvedInstances\(\)", r"Facade::setFacadeApplication\(",
             label="a fresh Testbench application for an environment criterion, restored in finally: unset the keys in "
                   "$_ENV and $_SERVER, Env::enablePutenv(), Container::setInstance(), Facade::clearResolvedInstances(), "
                   "Facade::setFacadeApplication()", row=312)

    def test_a_gate_on_web_routes_sets_an_app_key_in_the_test(self):
        # Row 319 (b)
        note(self, r"\bweb\b", r"(app key|app\.key|APP_KEY)", r"phpunit\.xml",
             label="a Testbench gate hitting web routes sets an app key in the test, never in phpunit.xml", row=319)

    def test_an_invalid_input_test_may_narrow_with_an_inline_var(self):
        # Row 331
        note(self, r"inline", r"@var", r"invalid",
             label="an invalid-input test may narrow the value it feeds with an inline @var", row=331)


class PackagePitfalls(unittest.TestCase):
    def test_publishing_through_the_testbench_cli_with_laravel_dot_writes_into_the_package(self):
        # Row 323
        pitfall(self, 323, r"laravel: \./", r"testbench", r"publish", r"config",
                label="with testbench.yaml `laravel: ./`, publishing from the Testbench CLI writes into the package's own config")

    def test_config_handed_to_another_package_is_never_written_in_register(self):
        # Row 324
        pitfall(self, 324, r"another package", r"register\(\)", r"(nested|shallow|array_merge)",
                label="writing into another package's config in register() clobbers its nested arrays")

    def test_validate_and_forward_in_the_same_booting_callback(self):
        # Rows 324 and 328
        pitfall(self, 328, r"booting\(", r"validat", r"forward", r"same",
                label="validate and forward in the same booting() callback")

    def test_the_handoff_is_tested_with_non_default_values(self):
        # Row 324
        pitfall(self, 324, r"non-default", r"(sibling|nested|other) keys?",
                label="test the hand-off with non-default values of the sibling keys")

    def test_a_class_component_takes_only_its_own_props_and_resolves_services_in_render(self):
        # Rows 325 and 330
        pitfall(self, 330, r"constructor", r"props", r"render\(\)", r"(service|attribute)",
                label="a class component's constructor takes only its own props; services resolve in render()")

    def test_a_runtime_view_name_needs_an_exists_guard_for_larastan(self):
        # Row 325 (b)
        pitfall(self, 325, r"exists\(\)", r"view-string",
                label="Larastan types Factory::make() as view-string: a runtime view name needs an exists() guard")


class SetupPhpstanDocs(unittest.TestCase):
    def test_the_phpstan_docs_name_the_pest_plugin_for_tests(self):
        # Row 314, docs half: the choice in the contract (Pest's PHPStan plugin when required)
        body = section(read(REPO / "docs/profile.md"), "PHPStan")
        self.assertTrue(body, "docs/profile.md has no ## PHPStan section")
        line_in(self, body, r"pestphp/pest-plugin-phpstan", r"\btests\b",
                label="docs/profile.md PHPStan: tests are analysed with Pest support through pestphp/pest-plugin-phpstan")


if __name__ == "__main__":
    unittest.main()
