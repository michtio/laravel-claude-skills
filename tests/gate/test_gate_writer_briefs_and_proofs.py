"""Gate writer rules from the second field-test pass: reading the brief, passability, test design, amendments,
consolidation, the secret scan and non-Pest suites.

Requirements R15, R16 (agent rules), R22 (locked gates). Gaps rows 190, 192, 198, 199, 207, 214, 215, 216, 217,
220, 224, 227, 233, 234, 237, 238, 242, 250, 254, 255, 258, 262 and 268 (gate writer halves).
Contract: tests/S11d/CONTRACT.md, section 2.

As in the earlier agent gates, a rule counts only when one paragraph or bullet of the agent's own file carries
it by its operative words. Patterns are case-insensitive except tokens wrapped in (?-i:...).

Run: python3 -m unittest discover -s tests/gate -p 'test_gate_writer_briefs_and_proofs.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in, section  # noqa: E402


def text(test: unittest.TestCase) -> str:
    return agent(test, "laravel-gate-writer")


class ReadingTheBrief(unittest.TestCase):
    def test_the_brief_may_name_the_slice_block_and_decisions_rows(self):
        # Rows 192, 215 and 268: briefs for S10, S10b, S11 and AK-S6 all pointed the writer at the spec
        line = line_in(self, section(text(self), "Reading the brief"), r"(slice block|plan block)", r"decisions",
                       r"(brief names|names them|the brief points|named in the brief)",
                       label="the PRD's decisions rows and the slice's plan block may be read when the brief names them")
        self.assertRegex(line, r"(?i)(quote|cite|hand-back|Open)",
                         "the line says the spec text relied on is quoted or cited in the hand-back")

    def test_the_caller_brief_wins_over_the_agent_default(self):
        # Row 192
        line_in(self, text(self), r"(caller's brief|the brief) wins", r"(spec|plan\.md|default)",
                label="when a caller's brief points at the spec, the caller's brief wins, with the spec text quoted in the hand-back")

    def test_fixture_and_stub_paths_named_in_the_brief_may_be_written(self):
        # Row 268
        line_in(self, section(text(self), "Rules"), r"only under `?tests/", r"(fixture|stub)", r"(brief names|named (by|in) the brief)",
                label="write only under tests/, plus fixture and stub paths the brief names")

    def test_an_earlier_slice_criterion_is_extended_in_a_new_file(self):
        # Row 199
        line_in(self, text(self), r"(extend|extension)", r"(earlier|previous|locked) slice", r"new (feature-named )?file",
                r"(group|AC)", label="extending an earlier slice's criterion goes in a new feature-named file with the same AC group, unless the brief names the locked file in amendment mode")

    def test_a_package_rule_from_the_pitfalls_is_pinned_in_the_first_slice(self):
        # Row 190, gate writer half
        line_in(self, text(self), r"final", r"provider", r"first slice",
                label="a package slice pins the package-authoring rules (a final provider) from the first slice")


class NonPestSuites(unittest.TestCase):
    def test_a_non_pest_runner_has_its_own_branch(self):
        # Row 192
        line = line_in(self, text(self), r"(unittest|non-Pest|another runner)", r"docstring", r"(command|run)",
                       label="non-Pest suites (unittest): ids in class docstrings and one runnable command per id or file")
        self.assertRegex(line, r"(?i)(formatter|none)", "the non-Pest branch names the project's formatter or none")


class Passability(unittest.TestCase):
    def test_the_red_line_must_be_the_criterion_expectation(self):
        # Row 220: red because an earlier class_exists guard fired, so the helper bug was never seen
        line_in(self, text(self), r"red", r"(expectation|assertion) the criterion", r"(earlier guard|never an? (earlier|guard))",
                label="read the red line: it must be the expectation the criterion names, never an earlier guard")

    def test_passability_is_proved_without_editing_src_in_the_checkout(self):
        # Rows 220 and 237
        line = line_in(self, text(self), r"passability", r"(worktree|tests/ stub|stub under `?tests/)", r"src",
                       label="prove passability in a scratch worktree or with a stub under tests/, never by editing src/ in the checkout")
        self.assertRegex(line, r"(?i)\bcmp\b", "the checkout fallback restores from a backup and checks it with cmp")
        self.assertRegex(line, r"(?i)git status", "the checkout fallback ends with git status showing no src change")

    def test_a_forbidden_stub_is_reported_as_untested_past_the_binding(self):
        # Row 198
        line = line_in(self, text(self), r"(forbid|refuse|not allowed)", r"stub", r"Passability",
                       label="when the brief or the harness forbids the stub, say on Passability: that the reasons are uniform and untested past the binding")
        self.assertRegex(line, r"(?i)(framework-only|framework code|harness probe)", "the fallback runs framework-only harness probes")
        self.assertRegex(line, r"(?i)(first own-assertion|own assertion)", "the caller asks the builder for each test's first own-assertion failure")


class TestDesign(unittest.TestCase):
    def test_a_type_is_checked_before_it_is_mocked_by_name(self):
        # Row 216 (1)
        line_in(self, section(text(self), "Test design"), r"(interface_exists|class_exists|type exists)", r"mock",
                label="check that a type exists before mocking it by name (Mockery declares a missing one)")

    def test_ids_on_events_are_asserted_on_their_natural_type(self):
        # Row 207, gate writer half
        line_in(self, text(self), r"ids?", r"event", r"toBe", r"(string cast|\(string\)|cast)",
                label="assert ids on events with toBe on the member's natural key type, never through a string cast")

    def test_an_anchored_pattern_gate_has_a_trailing_newline_row(self):
        # Row 224, gate writer half
        line_in(self, text(self), r"anchored", r"trailing.newline",
                label="every anchored-pattern gate carries a trailing-newline row next to its listed bad values")

    def test_git_behaviour_tests_build_their_env_from_scratch(self):
        # Row 217, gate writer half
        line_in(self, text(self), r"(variable|env)", r"git", r"(from scratch|never from `?os\.environ`?|never inherit)",
                label="a test comparing git behaviour with and without a variable builds its env from scratch")

    def test_per_user_state_gets_a_temp_home_per_subprocess(self):
        # Row 242
        line_in(self, text(self), r"(per-user|HOME|XDG)", r"(temp|temporary) home", r"subprocess",
                label="a test of per-user state builds the full environment per subprocess from a temp home, never inherited")

    def test_a_test_reading_an_earlier_commit_names_the_history_it_needs(self):
        # Row 250, gate writer half
        line_in(self, text(self), r"earlier commit", r"(history|fetch-depth|checkout depth)", r"(docstring|Constraints)",
                label="a test that reads an earlier commit names the CI history it needs in its docstring and Constraints line")

    def test_a_fixture_that_runs_the_secret_scan_is_its_own_repository(self):
        # Row 255, gate writer half
        line_in(self, text(self), r"fixture", r"(secret scan|gitleaks)", r"(own git repositor|git init)",
                label="a fixture that runs the secret scan is its own git repository")

    def test_a_ruling_about_agent_behaviour_is_pinned_where_the_agent_reads_it(self):
        # Row 258
        line_in(self, text(self), r"ruling", r"(agent|session) behaviou?r", r"(skill|agent file)",
                label="a ruling about agent behaviour is pinned in the skill or agent file that the agent loads")

    def test_a_consent_or_command_key_is_specified_from_the_runner_grammar(self):
        # Row 262, gate writer half
        line_in(self, text(self), r"(consent|command key)", r"grammar", r"refuse",
                label="a consent or command key is gated from the runner's grammar plus refuse-what-it-cannot-parse")

    def test_a_ddev_exec_command_with_metacharacters_is_one_quoted_string(self):
        # Row 214, gate writer half
        line_in(self, text(self), r"ddev exec", r"(metacharacter|pipe|\|)", r"(double-quoted|one quoted string|one string)",
                label="a ddev exec command with shell metacharacters in an argument goes in one double-quoted string")


class AmendmentsAndConsolidation(unittest.TestCase):
    def test_an_amendment_greps_every_form_of_a_moved_pin(self):
        # Row 227, agent rule half
        line = line_in(self, section(text(self), "Amendments"), r"(pinned value|byte pin|hash)", r"grep",
                       r"(every form|blob|sha256)", label="an amendment that moves a pinned value greps the whole repo for every form of the old value")
        self.assertRegex(line, r"(?i)hand-back", "the grep and its hits go on the hand-back")

    def test_a_consolidation_hand_back_accounts_for_every_removed_test_name(self):
        # Row 233
        line_in(self, text(self), r"(removed|cut) (test )?names?", r"(base|tip)", r"(account|named cut|merge|rename)",
                label="diff the test descriptions per file between base and tip and account for every removed name")

    def test_consolidation_has_its_own_section(self):
        # Row 234
        body = section(text(self), "Consolidation")
        self.assertTrue(body, "laravel-gate-writer.md has no '## Consolidation ...' section")
        line_in(self, body, r"(cut|merge)", r"surviving test", label="cuts and merges cite the surviving test")
        line_in(self, body, r"dataset", r"(keep|kept)", label="a merge keeps every dataset value unless the reason says why")
        line_in(self, body, r"requirement map", r"(per-file|count)", label="the requirement map and the per-file counts go on the hand-back")
        line_in(self, body, r"green", r"mutation", label="a green-by-design gap test carries a mutation line")

    def test_a_merge_never_widens_a_throws_message_substring(self):
        # Row 238, gate writer half
        line_in(self, text(self), r"(->throws|toThrow)", r"substring", r"(widen|row)",
                label="a dataset merge never widens ->throws(Class, 'substring'); the message substring comes from the row")


class SecretScan(unittest.TestCase):
    def test_the_scan_runs_inside_ddev_when_the_host_has_none(self):
        # Rows 216 (2) and 254
        line_in(self, text(self), r"ddev exec gitleaks", r"(host|not on the host|has none)",
                label="run `ddev exec gitleaks dir` before every gate commit when the host has no gitleaks")

    def test_a_full_sha_is_never_committed_without_the_allow_marker(self):
        # Row 254
        line_in(self, text(self), r"40", r"(hex|sha)", r"gitleaks:allow",
                label="never commit a 40-hex literal without `# gitleaks:allow`")


if __name__ == "__main__":
    unittest.main()
