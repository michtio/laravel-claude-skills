"""Findings of the second field-test pass over a finished package: the upgrade recipe, Foundation and
laravel/framework, house-style names a spec fixed, cache store types, burn order, Login listeners, password
confirmation and remember me, racer barriers, nested package config, ids left in test literals, Boost's file
layout rule, and a whole-package audit mode for the reviewers.

Requirements R1, R2, R5 (pitfalls and testing notes), R6 (house style), R8 (setup docs), R14, R16 (review agents).
Gaps rows 282, 284 to 294.
Contract: tests/S11d/CONTRACT.md, section 12. Pitfalls and notes are read as in tests/SkillContent/CONTRACT.md
section 1 (pitfall(), note()).

Run: python3 -m unittest discover -s tests/gate -p 'test_stores_sessions_naming_and_audits.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import CORE, REPO, SKILLS, agent, first_line, house_style_block, line_in, note, pitfall, read, section  # noqa: E402

REVIEWERS = ("laravel-reviewer", "laravel-reviewer-deep")


class UpgradeRecipe(unittest.TestCase):
    def test_the_readme_has_an_upgrade_recipe(self):
        # Row 282: composer update moved the pin, and Boost's copies stayed stale with no warning
        body = section(read(REPO / "README.md"), "Upgrad")
        self.assertTrue(body, "README.md has no '## Upgrading' section")
        for needle, why in ((r"composer update", "composer update the package"), (r"claude-skills:setup", "rerun the setup"),
                            (r"boost:update", "refresh Boost's copies"), (r"--check", "end with the setup's --check")):
            self.assertRegex(body, needle, f"the upgrade section does not {why}")
        self.assertLess(body.index("composer update"), body.index("boost:update"), "boost:update comes after composer update")


class FoundationAndFramework(unittest.TestCase):
    def test_a_package_on_foundation_requires_laravel_framework(self):
        # Row 284 (extends 190): the skills said never laravel/framework, against an owner ruling
        pitfall(self, 284, r"Foundation", r"laravel/framework", r"(requires?|require)", r"(split components|illuminate/\*)",
                label="a package that uses Illuminate\\Foundation requires laravel/framework; split components only for Foundation-free packages")
        verdicts = sorted((SKILLS / "laravel-package-verdicts").rglob("*.md"))
        found = first_line(verdicts, (r"Foundation", r"laravel/framework"))
        self.assertIsNotNone(found, "the verdicts skill does not say a Foundation package requires laravel/framework")


class HouseStyleNames(unittest.TestCase):
    def test_the_naming_rule_applies_to_new_names(self):
        # Row 285
        line_in(self, house_style_block(read(CORE)), r"new names", r"(spec|release)", r"renam",
                label="the naming rule applies to new names; a name the spec fixes or a release ships is renamed only through the spec")


class Stores(unittest.TestCase):
    def test_a_number_read_from_a_cache_store_may_be_a_string(self):
        # Row 286
        pitfall(self, 286, r"(Redis|store)", r"string", r"is_int",
                label="a number read back from a cache store may be a string (Redis): parse digit strings, never is_int")

    def test_counter_tests_run_on_every_allowed_store(self):
        # Row 286, testing note
        note(self, r"(counter|window)", r"every store", row=286,
             label="counter and window tests run on every store the package allows")

    def test_select_then_update_is_not_race_free_on_its_own(self):
        # Row 287
        pitfall(self, 287, r"select", r"(update by primary key|then update)", r"(not race-free|race)", r"insert first",
                label="select-then-update is not race-free on its own; prefer insert first, then burn live rows with a lower id")
        pitfall(self, 287, r"newest", r"older", r"refus",
                label="test: consume the newest code, then the older one is refused")


class LoginListenersAndConfirmation(unittest.TestCase):
    def test_every_login_listener_uses_the_strict_remember_test(self):
        # Row 288
        pitfall(self, 288, r"every .?Login.? listener", r"viaRemember\(\)", r"getUser\(\)",
                label="every Login listener tells the remember path apart with viaRemember() && getUser() === $event->user")

    def test_password_confirm_is_not_guard_scoped(self):
        # Row 289 (a)
        pitfall(self, 289, r"password\.confirm", r"guard", r"password_confirmed_at",
                label="password.confirm reads auth.password_confirmed_at by time only, so a stamp in a shared session opens every guard's confirm")

    def test_remember_me_needs_a_string_password_hash(self):
        # Row 289 (b)
        pitfall(self, 289, r"remember", r"getAuthPassword\(\)", r"string",
                label="remember me needs getAuthPassword() to be a string; a passwordless member can never sign back in by the recaller")


class TestingNotes(unittest.TestCase):
    def test_a_racer_reports_a_late_arrival(self):
        # Row 290
        note(self, r"racer", r"late", r"RESULT:", row=290,
             label="a racer reports late (now past start_at before waiting) in its RESULT: line; the parent asserts none was late")

    def test_config_before_registration_sets_whole_sub_arrays(self):
        # Row 291
        note(self, r"(before|precede)", r"regist", r"whole sub-arrays?", row=291,
             label="when config must precede registration, set whole sub-arrays")
        note(self, r"nested defaults", r"(constant|code)", row=291,
             label="one test asserts the config file's nested defaults equal the code constants the provider backfills")

    def test_string_literals_carry_no_slice_or_round_id(self):
        # Row 292
        note(self, r"slice or round id", r"string literals?", r"(route|store|container key)", row=292,
             label="no slice or round id in string literals either: routes, store names, container keys, temp prefixes")

    def test_a_rename_updates_every_citation_of_the_old_test_name(self):
        # Row 292
        note(self, r"renam", r"(src/|docs)", r"citation", row=292,
             label="a rename greps src/ and the docs for the old test names and updates every citation in the same change")

    def test_feature_naming_replaces_boost_file_layout_rule(self):
        # Row 293
        note(self, r"Boost", r"\{ClassName\}Test\.php", r"feature", row=293,
             label="feature-named files replace Boost's {ClassName}Test.php file-layout rule for gate files")


class AuditMode(unittest.TestCase):
    def test_the_reviewers_have_a_whole_package_audit_mode(self):
        # Row 294
        for stem in REVIEWERS:
            with self.subTest(agent=stem):
                line = line_in(self, agent(self, stem), r"audit", r"empty tree", r"(area|areas)",
                               label="an audit mode: the base is the empty tree, the work split by area, no gate or lock lines")
                self.assertRegex(line, r"(?i)(no gate|lock)", "the audit mode says there are no gate or lock lines")

    def test_isolation_checks_a_flushed_redis_database(self):
        # Row 294
        for stem in REVIEWERS:
            with self.subTest(agent=stem):
                line_in(self, agent(self, stem), r"(?-i:Redis)", r"(flush|flushdb)", r"(database index|host)",
                        label="isolation also checks the Redis database index and host when the suite flushes Redis")


if __name__ == "__main__":
    unittest.main()
