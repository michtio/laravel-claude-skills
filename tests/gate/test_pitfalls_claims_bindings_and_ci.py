"""Pitfalls and testing notes from the second field-test pass: claims and give-backs, insert-or-ignore, catch blocks
inside transactions, container bindings, package singletons, CI steps, consent keys and stack facts.

Requirements R1, R2 (pitfalls with a gap line and a source), R5 (testing notes). Gaps rows 189, 190, 197, 200, 201,
202, 203, 205, 206, 209, 210, 211, 216, 220, 223, 226, 228, 235, 239, 241, 244, 245, 249, 253, 260, 264, 266, 270,
274 and 275.
Contract: tests/S11d/CONTRACT.md, section 5, read as tests/SkillContent/CONTRACT.md section 1 describes:
- pitfall(): one line of a laravel-pitfalls reference carries the item; that file has a Gap: line, and its
  `## <stem>` section in the git-ignored internal-docs/pitfall-sources.md cites the row (where internal-docs/
  exists). Which reference is the builder's choice.
- note(): one line of laravel-pitfalls/references/testing.md carries the note, cited under `## testing`.

Run: python3 -m unittest discover -s tests/gate -p 'test_pitfalls_claims_bindings_and_ci.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import note, pitfall  # noqa: E402


class ClaimsAndGiveBacks(unittest.TestCase):
    def test_the_interleave_hook_is_vacuous_for_a_read_free_claim(self):
        # Row 200
        pitfall(self, 200, r"interleave", r"(read-free|no SELECT|without a read)", r"read-then-write",
                label="the interleave hook never fires on a read-free claim; the proof is the read-then-write mutation")

    def test_a_claim_is_released_when_its_side_effect_fails(self):
        # Row 202
        pitfall(self, 202, r"claim", r"side effect", r"(release|give(s)? (it )?back|give-back)", r"stamped",
                label="claim-then-side-effect flows release the claim when the side effect fails, touching only the row the claim stamped")
        pitfall(self, 202, r"(push|queue)", r"throw", r"jobs table",
                label="test the release with a queue connection whose push throws (database driver, no jobs table)")

    def test_a_give_back_on_a_known_flag_row_is_best_effort(self):
        # Row 205
        pitfall(self, 205, r"give-?back", r"(whoever inserted|who(ever)? inserted|any racer)", r"best effort",
                label="when the row's existence is the known flag, a give-back deletes the stamped row whoever inserted it, and is best effort")


class InsertOrIgnore(unittest.TestCase):
    def test_values_are_bounded_to_the_column_before_insert_or_ignore(self):
        # Row 203
        pitfall(self, 203, r"(insertOrIgnore|INSERT IGNORE|insert-or-ignore)", r"truncat", r"(width|length)",
                label="INSERT IGNORE turns truncation into a warning: validate width and form before insert-or-ignore")

    def test_every_unique_key_column_is_bounded_ids_included(self):
        # Row 206 (1)
        pitfall(self, 206, r"(insertOrIgnore|INSERT IGNORE|insert-or-ignore)", r"unique key", r"(ids? included|every column)",
                label="bound every column of the unique key, ids included, before insert-or-ignore")


class CatchBlocksInTransactions(unittest.TestCase):
    def test_a_swallowed_query_exception_rethrows_inside_a_transaction(self):
        # Row 206 (2)
        pitfall(self, 206, r"QueryException", r"transactionLevel\(\)", r"rethrow",
                label="a catch-and-log around a query rethrows when the transaction level is above 0")

    def test_the_rethrow_comes_after_every_fail_closed_step(self):
        # Row 209
        pitfall(self, 209, r"rethrow", r"catch", r"(fail-closed|sign(s)? out|signOut)",
                label="a rethrow added to a catch runs after every fail-closed step in it (sign out first, then throw)")

    def test_the_level_is_read_on_the_connection_that_failed(self):
        # Row 210
        pitfall(self, 210, r"getConnectionName\(\)", r"transactionLevel",
                label="test the transaction level of the connection the exception names, DB::connection($e->getConnectionName())")

    def test_the_connection_name_recipe_cites_the_source(self):
        # Row 211 (1)
        pitfall(self, 211, r"getConnectionName", r"Connection\.php",
                label="cite Connection.php next to the getConnectionName() recipe")

    def test_sign_out_under_a_rolled_back_transaction_uses_the_file_driver(self):
        # Row 211 (2)
        note(self, r"sign[- ]?out", r"transaction", r"file (session )?driver", row=211,
             label="prove a sign-out under a rolled-back transaction on the file session driver, never the database one")


class Bindings(unittest.TestCase):
    def test_a_package_singleton_never_captures_a_swappable_collaborator(self):
        # Row 201
        pitfall(self, 201, r"singleton", r"constructor", r"(dispatcher|mailer|swappable|rebind)", r"per call",
                label="a package singleton never captures a swappable collaborator in its constructor; resolve it per call")

    def test_an_alias_of_a_swappable_class_is_removed_by_instance(self):
        # Row 228
        pitfall(self, 228, r"alias", r"instance\(\)", r"(remov|detach|unset)",
                label="never alias a documented swappable class: instance() or bind() on an alias silently removes it")

    def test_a_guarded_write_keeps_updated_at(self):
        # Row 226
        pitfall(self, 226, r"updated_at", r"toBase\(\)",
                label="a guarded write that must leave updated_at alone goes through ->toBase()->update(...)")


class PackagesAndCi(unittest.TestCase):
    def test_foundation_has_no_split_package(self):
        # Row 190
        pitfall(self, 190, r"Foundation", r"laravel/framework", r"split",
                label="Illuminate\\Foundation has no split package: require laravel/framework, or stay off Foundation helpers and traits")

    def test_a_framework_matrix_pins_with_update_with(self):
        # Row 223
        pitfall(self, 223, r"composer update", r"--with", r"laravel/framework", r"require --dev",
                label="pin the framework in a CI matrix with composer update --with, never composer require --dev")

    def test_run_steps_use_bash_e(self):
        # Row 239
        pitfall(self, 239, r"run:", r"bash -e", r"\|\| true",
                label="a GitHub Actions run: step uses bash -e: a bare check fails the step; || true for one that must not")


class SecurityAndConsent(unittest.TestCase):
    def test_a_widened_character_check_keeps_the_old_allowed_characters(self):
        # Row 241
        pitfall(self, 241, r"Unicode", r"categor", r"(tab|newline)", r"must-still-pass",
                label="widening a character check to a Unicode category pins the characters the old check allowed as a must-still-pass case")

    def test_repo_identity_drops_every_git_variable(self):
        # Row 244
        pitfall(self, 244, r"GIT_\*", r"GIT_CONFIG_NOSYSTEM",
                label="drop every GIT_* variable and set GIT_CONFIG_NOSYSTEM=1 before reading repo identity")

    def test_containment_compares_file_identity(self):
        # Row 245
        pitfall(self, 245, r"containment", r"(samefile|file identity)",
                label="containment checks compare file identity, not only real-path strings")

    def test_artisan_runs_app_code(self):
        # Row 253
        pitfall(self, 253, r"(?-i:artisan)", r"(boots|runs) (the )?(whole )?app", r"(approv|hash|cach)",
                label="php artisan boots the app, so approving, caching or hashing a command by artisan's bytes covers almost nothing")

    def test_a_consent_key_covers_every_repo_file_and_refuses_the_rest(self):
        # Row 260
        pitfall(self, 260, r"consent", r"(every|each) repo(sitory)? file", r"refuse",
                label="consent keyed on a command string keys every repo file the command touches and refuses what it cannot resolve")


class EnvironmentsAndResets(unittest.TestCase):
    def test_a_mounted_approot_is_stopped_before_it_is_replaced(self):
        # Row 264
        pitfall(self, 264, r"(?-i:DDEV)", r"(mount|approot)", r"ddev stop",
                label="replacing a directory a running DDEV container mounts leaves it on the deleted inode: ddev stop first, or sync in place")

    def test_a_reused_working_copy_needs_an_ignored_file_clean(self):
        # Row 274
        pitfall(self, 274, r"git clean -fdx", r"(ignored|\.env)",
                label="a reusable copy needs git clean -fdx with vendor/ and .ddev/ excluded and ignored base files restored")

    def test_clean_exclusions_are_anchored(self):
        # Row 275
        pitfall(self, 275, r"-e /vendor", r"anchor",
                label="anchor top-level git clean exclusions as -e /vendor -e /.ddev")

    def test_the_l13_request_forgery_middleware(self):
        # Row 270
        pitfall(self, 270, r"PreventRequestForgery", r"preventRequestForgery", r"runningUnitTests",
                label="Laravel 13's PreventRequestForgery and preventRequestForgery(except:), skipped while runningUnitTests()")


class TestingNotes(unittest.TestCase):
    def test_reflection_tests_enumerate_by_namespace(self):
        # Row 189, testing note half
        note(self, r"reflection", r"(namespace|directory)", r"(fixed (class )?list|list of class|by name)", row=189,
             label="reflection tests over source enumerate by namespace or directory, not a fixed class list")

    def test_a_cannot_be_resolved_branch_is_reached_by_a_throwing_binding(self):
        # Row 197, testing note half
        note(self, r"bind", r"throw", r"(resolv|resolution)", row=197,
             label="the bind-to-throw recipe for 'cannot be resolved' branches")

    def test_a_type_is_checked_before_it_is_mocked_by_name(self):
        # Row 216
        note(self, r"Mockery::mock", r"(interface_exists|class_exists)", row=216,
             label="Mockery::mock('Missing\\\\Interface') declares the type for the run: check interface_exists() first")

    def test_forward_static_call_needs_a_class_scope(self):
        # Row 220
        note(self, r"forward_static_call", r"(class scope|call_user_func)", row=220,
             label="never use forward_static_call outside a class; use call_user_func")

    def test_named_arguments_cannot_follow_unpacking(self):
        # Row 235 (1)
        note(self, r"named argument", r"unpack", row=235,
             label="unpack the whole argument set instead of unpacking after named arguments")

    def test_a_locale_test_requires_the_copy_to_differ(self):
        # Row 235 (2)
        note(self, r"locale", r"render", r"differ", row=235,
             label="a locale test renders the message in two locales and requires each line to differ, so a missing key fails it")

    def test_a_setup_script_is_tested_with_a_fake_tool_on_path(self):
        # Row 249
        note(self, r"fake", r"PATH", r"cop(y|ies) (of )?the script", row=249,
             label="gate a shell setup script by copying it to a temp checkout and putting a fake tool first on PATH")

    def test_pao_output_is_parsed_in_its_json_form(self):
        # Row 266
        note(self, r"pao", r"JSON", row=266,
             label="under an agent environment laravel/pao prints one JSON object; parse test names in its form")


if __name__ == "__main__":
    unittest.main()
