"""Each builder section that lost rules to the on-demand reference points at the reference section holding them.

S12n (R65) moved the lock-check loop form, the revert-to-prove script rules and the consolidation details into
resources/boost/skills/laravel-gated-build/references/builder-procedures.md. Besides the On demand bullet, the place
each rule left keeps one pointer line naming the reference section, so a builder reading that step finds the rest.
Each named section must exist in the reference.

Run: python3 -m unittest discover -s tests/gate -p 'test_builder_procedure_pointers.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from builder_procedures import REFERENCE  # noqa: E402
from skill_content import agent, read, section  # noqa: E402

POINTERS = (
    ("Gate tests", "Lock-check loop"),
    ("Revert-to-prove", "Revert-to-prove"),
    ("Consolidation mode", "Consolidation mode"),
)


class BuilderSectionsPointAtTheirMovedRules(unittest.TestCase):
    """R65: no moved rule is lost to a reader of the step it left."""

    def test_each_section_names_the_reference_section_that_holds_its_moved_rules(self):
        builder = agent(self, "laravel-builder")
        reference = read(REFERENCE)
        for agent_heading, ref_heading in POINTERS:
            with self.subTest(section=agent_heading):
                body = section(builder, agent_heading)
                self.assertRegex(body, rf"the reference's {re.escape(ref_heading)} section",
                                 f"`## {agent_heading}` has no line pointing at the reference's {ref_heading} section")
                self.assertTrue(section(reference, ref_heading).strip(),
                                f"builder-procedures.md has no `## {ref_heading}...` section")


if __name__ == "__main__":
    unittest.main()
