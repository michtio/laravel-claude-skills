"""A consumer package that requires a sibling through a Composer path repository tests whatever the sibling's working
tree holds (the vendor symlink points into it, and DDEV mounts it). From a package's S4 review: while a builder edited
the sibling on a feature branch, the consumer's review run got 2 failures, then many, then a fatal contract mismatch.
The rule: never run the consumer's suite while the sibling is being built; test it against a pinned sibling ref (a
`git worktree add` of the sibling at the ref, or a local CI run whose path repository names that ref) instead. The
gate writer's own line was amended by R134 (tests/S12aa/CONTRACT.md, Round 2): a pinned ref through the project's local CI
runner, never a worktree.

Requirement R62 (AC116 to AC118). Gaps row 430. The orchestrator's half (consumer and sibling builds scheduled apart)
is R64, AC124 (tests/gate/test_gated_build_orchestrator_scope_checkouts_and_siblings.py).
Contract: tests/S12m/CONTRACT.md, section 4.

The pitfall counts when the first line over the laravel-pitfalls references naming the sibling and its build carries
it (the reference keeps its Gap line, and its section of the git-ignored internal-docs/pitfall-sources.md cites row
430); each agent rule when the first line of the agent file with its leading patterns carries it.

Run: python3 -m unittest discover -s tests/gate -p 'test_path_repository_sibling_builds.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in, pitfall  # noqa: E402

BUILT = r"\b(being built|mid-build|under construction)\b"


class SiblingPitfall(unittest.TestCase):
    """R62, AC116 (row 430): the environments pitfall says a consumer's suite never runs while the sibling is built."""

    def test_a_consumer_suite_never_runs_while_its_path_repository_sibling_is_being_built(self):
        line = pitfall(self, 430, r"\bsibling", BUILT,
                       label="a consumer's suite never runs while its path-repository sibling is being built; it runs "
                             "against a pinned sibling ref")
        self.assertRegex(line, r"(?i)\bconsumer", "the consumer's suite is the one at risk")
        self.assertRegex(line, r"(?i)\bnever\b", "the refusal phrase: never run it then")
        self.assertRegex(line, r"(?i)\bref\b", "the alternative: a pinned sibling ref")
        self.assertRegex(line, r"(?i)\bworktree\b", "a worktree of the sibling at that ref")


class GateWriterSibling(unittest.TestCase):
    """R62, AC117 (row 430): the gate writer never runs a consumer's suite while its sibling is being built."""

    def test_the_gate_writer_never_runs_a_consumer_suite_during_a_sibling_build(self):
        line = line_in(self, agent(self, "laravel-gate-writer"), r"\bsibling", BUILT,
                       label="never run a consumer's suite while its path-repository sibling is being built; run it "
                             "against a pinned sibling ref")
        self.assertRegex(line, r"(?i)\bconsumer", "the consumer's suite")
        self.assertRegex(line, r"(?i)\bnever\b", "never then")
        self.assertRegex(line, r"(?i)\bref\b", "a pinned sibling ref")
        self.assertRegex(line, r"(?i)local CI runner", "the pinned ref is run through the project's local CI runner")
        self.assertRegex(line, r"(?i)\bnever\b[^.;]*\bworktree\b", "never in a worktree of the sibling (R134)")


class ReviewersSibling(unittest.TestCase):
    """R62, AC118 (row 430): a reviewer reruns a consumer's gate only when its sibling is not being built."""

    def check(self, stem: str) -> None:
        line = line_in(self, agent(self, stem), r"\bsibling", r"\bpath repositor",
                       label=f"{stem}: a consumer that requires a sibling through a path repository is rerun only when "
                             f"the sibling is not being built, else claimed, not rerun")
        self.assertRegex(line, BUILT, "the sibling's build is the condition")
        self.assertRegex(line, r"(?i)\bnot rerun\b", "the refusal: claimed, not rerun")
        self.assertRegex(line, r"(?i)\bref\b", "or the rerun uses a pinned sibling ref")

    def test_the_reviewer(self):
        self.check("laravel-reviewer")

    def test_the_deep_reviewer(self):
        self.check("laravel-reviewer-deep")


if __name__ == "__main__":
    unittest.main()
