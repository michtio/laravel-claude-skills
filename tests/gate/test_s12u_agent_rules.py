"""S12u field learnings, agent half: the gate writer, both reviewers and the gated-build orchestrator reference.

R97 (AC202): gate writer: a passability count equal to the test count (per file), no mail-expecting helper for an
address that gets no mail, an encrypter-throws privacy row, a race test per row lock the plan demands.
R98 (AC203): both reviewers flag a plan-demanded row lock no race test pins, and a refusal routed through an existing
answer without saying which calls the answer covers.
R99 (AC204): the orchestrator reference: a lane clone with a renamed DDEV project rewrites the `web_environment`
service hostnames, and the isolation step compares them with the clone's own project name.
Contract: tests/S12u/CONTRACT.md. Rows 482, 483, 485, 486 and 487 of internal-docs/skills-gaps.md.

Each rule counts when ONE line (a paragraph, a bullet or a table row) carries it by its operative words. The gate writer
is the agent file plus the references of laravel-gated-build that it points to (AC202 allows either).

Run: python3 -m unittest tests.gate.test_s12u_agent_rules -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import REPO, SKILLS, agent, line_in, read  # noqa: E402

REFERENCES = SKILLS / "laravel-gated-build/references"
ORCHESTRATOR = REFERENCES / "orchestrator.md"


def gate_writer(test: unittest.TestCase) -> str:
    """agents/laravel-gate-writer.md followed by every reference of laravel-gated-build."""
    return agent(test, "laravel-gate-writer") + "\n" + "\n".join(read(p) for p in sorted(REFERENCES.glob("*.md")))


class TheGateWriterReportsHonestly(unittest.TestCase):
    """R97, AC202."""

    def test_the_passability_count_equals_the_gates_test_count_per_file(self):
        line_in(self, gate_writer(self), r"passab", r"\bcount\b", r"\bequals?\b|\bsame as\b|\bmatch(es)?\b",
                r"test count|number of tests|gate'?s tests", r"per file",
                label="the passability count equals the gate's test count, per file")

    def test_a_helper_that_expects_a_mail_is_never_used_for_an_address_that_gets_none(self):
        line_in(self, gate_writer(self), r"helper", r"expect\w*", r"\bmail\b", r"address",
                r"gets? (no|none)|\bnone\b|no mail|never|not",
                label="a helper that expects a mail is not used for an address that gets none")

    def test_an_encrypter_throws_row_is_added_where_a_secret_is_stored(self):
        line_in(self, gate_writer(self), r"encrypter", r"\bthrows?\b", r"\brow\b", r"secret|privacy",
                label="an encrypter-throws privacy row where a secret is stored")

    def test_every_row_lock_the_plan_demands_gets_a_race_test(self):
        line_in(self, gate_writer(self), r"row lock", r"race test", r"\b(every|each)\b", r"plan",
                label="a race test for every row lock the plan demands")


class TheReviewersFlagTheTwoGaps(unittest.TestCase):
    """R98, AC203."""

    def _unpinned_lock(self, stem: str):
        line_in(self, agent(self, stem), r"row lock", r"race test|racer", r"unpinned|no (race )?test|not pinned|pins? it|pinned",
                label=f"{stem}: flag a plan-demanded row lock that no race test pins")

    def _refusal(self, stem: str):
        line_in(self, agent(self, stem), r"refusal", r"existing answer", r"which calls|covers|applies",
                label=f"{stem}: flag a refusal routed through an existing answer without saying which calls it covers")

    def test_the_reviewer_flags_an_unpinned_row_lock(self):
        self._unpinned_lock("laravel-reviewer")

    def test_the_reviewer_flags_a_refusal_routed_through_an_existing_answer(self):
        self._refusal("laravel-reviewer")

    def test_the_deep_reviewer_flags_an_unpinned_row_lock(self):
        self._unpinned_lock("laravel-reviewer-deep")

    def test_the_deep_reviewer_flags_a_refusal_routed_through_an_existing_answer(self):
        self._refusal("laravel-reviewer-deep")


class TheOrchestratorRewritesALaneClonesHostnames(unittest.TestCase):
    """R99, AC204."""

    def test_a_lane_clone_with_a_renamed_project_rewrites_every_service_hostname_in_web_environment(self):
        line_in(self, read(ORCHESTRATOR), r"lane clone", r"web_environment", r"host ?names?", r"rewrit\w+",
                label="a lane clone with a renamed DDEV project rewrites every ddev-<project>-<service> hostname "
                      "in web_environment")

    def test_the_isolation_step_compares_the_hostnames_with_the_clones_project_name(self):
        line_in(self, read(ORCHESTRATOR), r"isolation", r"\bcompar\w+", r"project name", r"host ?names?|web_environment",
                label="the isolation step compares the hostnames with the clone's own project name")


if __name__ == "__main__":
    unittest.main()
