"""Builder and planner rules from the second field-test pass: consolidation mode, mutation proofs, existing tests,
the isolation check and plan blocks.

Requirements R15, R16, R17 (agent rules). Gaps rows 189, 191, 194, 197, 203, 209, 221, 222, 232, 247 and 279
(builder), 195, 214 and 262 (planner).
Contract: tests/S11d/CONTRACT.md, section 3.

A rule counts only when one paragraph or bullet of the agent's own file carries it by its operative words.

Run: python3 -m unittest discover -s tests/gate -p 'test_builder_consolidation_and_proofs.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in, section  # noqa: E402
from builder_procedures import builder_rules, builder_rules_section  # noqa: E402  (S12n amendment)


def builder(test: unittest.TestCase) -> str:
    return agent(test, "laravel-builder")


def consolidation(test: unittest.TestCase) -> str:
    body = builder_rules_section(test, "Consolidation mode")  # S12n amendment: agent file plus reference
    test.assertTrue(body.strip(), "laravel-builder.md has no Consolidation mode section")
    return body


class ConsolidationMode(unittest.TestCase):
    def test_the_suite_assertion_count_is_recorded_before_and_after(self):
        # Row 189: a moved class dropped two reflection assertions while tests/ stayed unchanged
        line_in(self, consolidation(self), r"assertion count", r"before", r"after", r"(drop|fewer)",
                label="record the suite's assertion count before and after and report any drop under Open with its cause")

    def test_a_merge_touching_an_uncovered_guard_is_not_made(self):
        # Row 191
        line_in(self, consolidation(self), r"guard", r"no test", r"(not made|never made|is not merged)", r"Open",
                label="a merge that touches a guard no test covers is not made; it goes under Open with the missing test named")

    def test_duplicates_are_found_by_what_they_read(self):
        # Row 194
        line_in(self, consolidation(self), r"duplicates?", r"(config key|input)", r"(shape|grep)",
                label="find duplicates by the config key or input they read, not by the guard's shape")
        line_in(self, consolidation(self), r"(\"every\"|\"nothing\"|every|nothing)", r"docblock", r"grep",
                label="a docblock that says every or nothing lists the grep that proves it")
        line_in(self, consolidation(self), r"lenient", r"(merged|ruling)",
                label="every lenient read the grep finds is merged or raised for a ruling")

    def test_names_defined_in_more_than_one_file_are_compared(self):
        # Row 279
        line_in(self, consolidation(self), r"(names|functions|methods)", r"more than one file", r"bod(y|ies)",
                label="list the names defined in more than one file and compare their bodies")
        line_in(self, consolidation(self), r"rule", r"restated", r"agents?",
                label="grep each rule restated across agents")


class MutationProofs(unittest.TestCase):
    def test_a_branch_is_called_unobservable_only_after_a_throwing_binding(self):
        # Row 197, builder half
        line_in(self, builder(self), r"(unobservable|cannot be observed)", r"(binding|bind)", r"throw",
                label="before calling a branch unobservable, try a container binding that throws or a fake")

    def test_a_revert_script_is_never_piped_into_head(self):
        # Row 247
        line = line_in(self, builder_rules_section(self, "Revert-to-prove"), r"\bhead\b", r"(pipe|\|)", r"(file|trap)",
                       label="never pipe a revert or mutation script into head; write its output to a file and restore in a trap")
        self.assertRegex(line, r"(?i)trap", "the copies are restored in a trap")

    def test_mutation_proofs_run_on_named_files_without_known_red_files(self):
        # Row 222
        line_in(self, builder_rules_section(self, "Revert-to-prove"), r"named (test )?files", r"(known red|red for another reason)",
                label="run mutation proofs on named test files, leaving out files known red for another reason")

    def test_existence_checks_are_literal_cat_file_lines(self):
        # Row 222
        line_in(self, builder(self), r"git cat-file -e <(sha|gate commit)>:<path>", r"literal",
                label="write gate-file existence checks as literal `git cat-file -e <sha>:<path>` lines, never a loop over specs")

    def test_a_fix_in_a_catch_block_tests_every_branch_it_serves(self):
        # Row 209, builder half
        line_in(self, builder(self), r"catch", r"branch", r"test",
                label="when a fix touches a catch block, list each branch the block serves and give each one a test")

    def test_doubles_that_extend_slice_classes_live_in_tests_support(self):
        # Row 203, builder half
        line_in(self, builder(self), r"doubles?", r"extend", r"tests/Support", r"(file scope|revert)",
                label="test doubles that extend slice classes live in tests/Support, never at file scope in a test file")


class ExistingTestsAndIsolation(unittest.TestCase):
    def test_a_ruled_contract_method_may_be_added_to_a_test_double(self):
        # Row 221
        line_in(self, builder(self), r"double extended with", r"(contract|ruled)",
                label="a method a ruled contract change requires may be added to a test double, listed as `<test>: double extended with <method>`")

    def test_the_isolation_check_reads_the_other_files_that_override_the_pin(self):
        # Row 232, builder half
        line = line_in(self, builder(self), r"testbench\.yaml", r"bootstrap", r"(isolat|pin)",
                       label="the isolation rule also reads testbench.yaml's env block and the PHPUnit bootstrap file")
        self.assertRegex(line, r"(?i)vendor", "a bootstrap under vendor/ is Composer's and is not judged")


class Planner(unittest.TestCase):
    def text(self):
        return agent(self, "laravel-planner")

    def test_a_consolidation_block_says_whether_message_text_may_change(self):
        # Row 195, planner half
        line_in(self, self.text(), r"consolidation", r"message", r"(may|whether)",
                label="a consolidation block states whether user-visible message text may change")

    def test_gate_commands_with_metacharacters_are_one_quoted_string(self):
        # Row 214, planner half
        line_in(self, self.text(), r"ddev exec", r"(metacharacter|pipe|\|)", r"(double-quoted|one quoted string|one string)",
                label="plans write a ddev exec gate command with shell metacharacters as one double-quoted string")

    def test_a_consent_key_is_specified_from_the_runner_grammar(self):
        # Row 262, planner half
        line_in(self, self.text(), r"(consent|command key)", r"grammar", r"refuse",
                label="spec a consent or command key from the runner's grammar plus refuse-what-it-cannot-parse")


if __name__ == "__main__":
    unittest.main()
