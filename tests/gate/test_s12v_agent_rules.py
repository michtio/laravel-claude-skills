"""S12v field learnings, agent half: the gate writer, the planner, both reviewers and the builder.

R102 (AC207): the gate writer and the planner say a per-setting gate ("green with <setting>=x, y, z") is a Pest dataset
that sets config per case, never an environment variable, when `phpunit.xml` forces that setting; the planner's plan
format (the template it returns) words such gates that way.
R104 (AC209): the gate writer and both reviewers name the per-route CSRF pin (a 419 without a token, for a
state-changing route whose CSRF comes only from a middleware group; the gate test switches the app out of the testing
environment); the reviewers flag a route that is unpinned.
R105 (AC210): the builder names the per-guard mutation in revert-to-prove, test counts pasted from the last run of the
exact gate command, the Larastan Testbench cache-file miss as a rerun reported with both runs, and the host shell rule
(POSIX or bash 3.2, no `mapfile`, associative arrays or `${var,,}`, with the macOS reason); the agent budget holds.
Rows 543 to 550 of internal-docs/skills-gaps.md. Contract: tests/S12v/CONTRACT.md.

Each rule counts when ONE line (a paragraph, a bullet or a table row) of the agent file carries it by its operative
words. The criteria read "the agent files", so the files themselves are read: not the references of laravel-gated-build.

Run: python3 -m unittest tests.gate.test_s12v_agent_rules -v
"""
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import REPO, agent, line_in, section  # noqa: E402

# The words of the per-setting gate rule, shared by the gate writer, the planner and its plan format.
PER_SETTING_GATE = (
    r"phpunit\.xml", r"\bforc\w+", r"\bdatasets?\b", r"\bconfig\b",
    r"green with|per[- ]setting|per case|each case|each value",
    r"env(ironment)? var\w*|\benv\b",
)
PER_SETTING_LABEL = ("a gate that is green with a setting at x, y, z is a Pest dataset that sets config per case, "
                     "never an environment variable, when phpunit.xml forces the setting")

# The per-route CSRF pin: a 419 without a token, per state-changing route.
CSRF_PIN = (r"\bCSRF\b", r"\b419\b", r"without a (CSRF )?token|no (CSRF )?token|missing (CSRF )?token|token (is )?missing",
            r"per[- ]route|each\b.*\broute|every\b.*\broute|state-changing route")
CSRF_PIN_LABEL = "a per-route CSRF pin: a 419 without a token for each state-changing route"
CSRF_FLAG = (r"\bCSRF\b", r"\bflag\w*", r"unpinned|not pinned|no (test|pin)|without a (test|pin)|no 419",
             r"\broutes?\b")
CSRF_FLAG_LABEL = "flag a state-changing route whose CSRF pin is missing"


class AGateIsGreenWithASettingAsConfigDatasets(unittest.TestCase):
    """R102, AC207."""

    def test_the_gate_writer_says_per_setting_gates_are_config_datasets_when_phpunit_forces_the_setting(self):
        line_in(self, agent(self, "laravel-gate-writer"), *PER_SETTING_GATE, label=PER_SETTING_LABEL)

    def test_the_planner_says_per_setting_gates_are_config_datasets_when_phpunit_forces_the_setting(self):
        line_in(self, agent(self, "laravel-planner"), *PER_SETTING_GATE, label=PER_SETTING_LABEL)

    def test_the_planners_plan_format_words_such_a_gate_that_way(self):
        body = section(agent(self, "laravel-planner"), "Plan format")
        self.assertTrue(body, "agents/laravel-planner.md has no `## Plan format` section (the plan template)")
        line_in(self, body, *PER_SETTING_GATE, label="the plan format (the plan template) words the gate that way: "
                + PER_SETTING_LABEL)


class EveryStateChangingRouteHasItsCsrfPin(unittest.TestCase):
    """R104, AC209."""

    def test_the_gate_writer_names_the_per_route_csrf_pin(self):
        line_in(self, agent(self, "laravel-gate-writer"), *CSRF_PIN, label=CSRF_PIN_LABEL)

    def test_the_gate_writer_switches_the_app_out_of_the_testing_environment_for_that_pin(self):
        line_in(self, agent(self, "laravel-gate-writer"), r"\bCSRF\b", r"\b419\b", r"\benvironment\b", r"\btesting\b",
                r"switch\w*|out of|leav\w+|away from",
                label="the CSRF pin test switches the app out of the testing environment (the framework skips the "
                      "check there)")

    def test_the_reviewer_names_the_per_route_csrf_pin(self):
        line_in(self, agent(self, "laravel-reviewer"), *CSRF_PIN, label=CSRF_PIN_LABEL)

    def test_the_reviewer_flags_an_unpinned_route(self):
        line_in(self, agent(self, "laravel-reviewer"), *CSRF_FLAG, label=CSRF_FLAG_LABEL)

    def test_the_deep_reviewer_names_the_per_route_csrf_pin(self):
        line_in(self, agent(self, "laravel-reviewer-deep"), *CSRF_PIN, label=CSRF_PIN_LABEL)

    def test_the_deep_reviewer_flags_an_unpinned_route(self):
        line_in(self, agent(self, "laravel-reviewer-deep"), *CSRF_FLAG, label=CSRF_FLAG_LABEL)


class TheBuilderRules(unittest.TestCase):
    """R105, AC210."""

    def test_each_guard_the_slice_adds_is_mutated_once_in_revert_to_prove_and_each_red_is_reported(self):
        line_in(self, agent(self, "laravel-builder"), r"mutat\w+", r"(each|every|per) guard|guard the slice adds",
                r"revert[- ]to[- ]prove", r"\bred\b", r"\bmiddleware\b", r"\bfilter\b", r"event dispatch",
                r"swapped call",
                label="mutate each guard the slice adds once (middleware, filter, event dispatch, swapped call) in "
                      "revert-to-prove and report each red")

    def test_the_hand_back_test_counts_are_pasted_from_the_last_run_of_the_exact_gate_command(self):
        line_in(self, agent(self, "laravel-builder"), r"\bpaste\w*", r"\bcounts?\b", r"hand-?back", r"last run",
                r"\bexact\b", r"gate command",
                label="paste the hand-back test counts from the last run of the exact gate command")

    def test_a_testbench_cache_file_miss_on_a_first_larastan_run_is_a_rerun_reported_with_both_runs(self):
        line_in(self, agent(self, "laravel-builder"), r"Larastan", r"Testbench", r"\bcache\b", r"\bfirst\b",
                r"re-?run", r"\bboth\b",
                label="a Testbench cache-file miss on a first Larastan run is a rerun, reported with both runs")

    def test_host_shell_scripts_keep_to_posix_sh_or_bash_3_2_because_macos_ships_it(self):
        # The literal `bash 3.2` is not required: tests/gate/test_builder_on_demand_procedures.py keeps that needle
        # out of the builder agent file (the moved lock-check loop rule), so a line says "3.2" without it.
        line_in(self, agent(self, "laravel-builder"), r"\bPOSIX\b", r"\bbash\b", r"\b3\.2\b", r"\bmacOS\b",
                r"\bmapfile\b", r"associative arrays?", r"\$\{\w+,,\}",
                label="host shell scripts use POSIX sh or bash 3.2 features (no mapfile, associative arrays or "
                      "${var,,}), since macOS ships bash 3.2")

    def test_the_agent_budget_still_holds_with_the_new_rules(self):
        run = subprocess.run([sys.executable, str(REPO / "scripts/agent_budget.py")], capture_output=True, text=True,
                             cwd=REPO)
        self.assertEqual(run.returncode, 0, "scripts/agent_budget.py fails on agents/\n" + run.stdout + run.stderr)


if __name__ == "__main__":
    unittest.main()
