"""Shared helper for the builder's rules after S12n: the agent file plus the reference it loads on demand.

S12n (R65) moves rarely needed builder sections (the lock-check loop form, the revert-to-prove and mutation script
rules, the consolidation details, the setup-change bullets) out of agents/laravel-builder.md into
resources/boost/skills/laravel-gated-build/references/builder-procedures.md, which the builder reads when its agent
file's pointer line names the trigger. The gates that pinned those rules in the agent file read the builder's rules
through this helper: the agent file and the reference together. Each such gate keeps its patterns and its intent
(the builder's rules carry the rule); only its target path widens (tests/S12n/CONTRACT.md section 3).

Standard library only.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import REPO, agent, read, section  # noqa: E402

REFERENCE = REPO / "resources/boost/skills/laravel-gated-build/references/builder-procedures.md"


def builder_rules(test: unittest.TestCase) -> str:
    """agents/laravel-builder.md followed by the on-demand reference (empty while the reference is absent)."""
    return agent(test, "laravel-builder") + "\n" + read(REFERENCE)


def builder_rules_section(test: unittest.TestCase, heading: str) -> str:
    """The level-2 section starting with `heading` in the agent file, followed by the reference's section of the
    same heading prefix (for example `## Revert-to-prove scripts and mutations` for `Revert-to-prove`)."""
    return section(agent(test, "laravel-builder"), heading) + "\n" + section(read(REFERENCE), heading)
