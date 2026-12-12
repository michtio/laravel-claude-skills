"""Both reviewers and the review checker's security lens check how a caller- or config-named class is built.

R136 (AC248), row 595 of internal-docs/skills-gaps.md. Contract: tests/S12aa/CONTRACT.md. A rule that validates a class
named by a caller or by config (an allowlist, `is_subclass_of`, an `instanceof` against a contract) also has to check how
the class is built at its call site: constructor arity and parameter types against the arguments the call site passes,
and that check runs before any write, so a class that passes the rule but cannot be built does not fail after a write.

Reading (each rule counts when ONE line carries it by its operative words; the wording around them is the builder's; all
matching is case-insensitive). The line holds `class`, a validation word (`valid...`, `allowlist`, `is_subclass_of`,
`instanceof`), `caller`, `config`, `constructor`, `arity`, `types`, `call site` and `before any write`.
- `agents/laravel-reviewer.md` and `agents/laravel-reviewer-deep.md`: one line each, anywhere in the file.
- `agents/laravel-review-checker.md`: the line is the security lens' own bullet (the `- **security**` item of `## Lenses`),
  the lens the checker takes for a security check.
Sample: "a rule that validates a class named by a caller or by config (an allowlist, `is_subclass_of`) also checks how the
class is built at its call site, the constructor's arity and parameter types against the arguments passed, and that check
runs before any write."

Run: python3 -m unittest discover -s tests/gate -p 'test_reviewers_check_how_a_named_class_is_built_at_its_call_site.py'
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import agent, line_in, section  # noqa: E402

PATTERNS = (r"\bclass(es)?\b", r"\bvalid\w+|\ballowlist\w*|is_subclass_of|instanceof", r"\bcaller\b", r"\bconfig\w*",
            r"\bconstructor\b", r"\barity\b", r"\b(parameter )?types?\b", r"\bcall[- ]site\b", r"\bbefore any write\b")
LABEL = ("a rule that validates a class named by a caller or by config also checks how the class is built at its call "
         "site (constructor arity and parameter types against the arguments passed), before any write")


def security_lens(test: unittest.TestCase) -> str:
    """The checker's `- **security**` bullet, or '' when the lenses section has none."""
    lenses = section(agent(test, "laravel-review-checker"), "Lenses")
    found = re.search(r"^- \*\*security\*\*[^\n]*$", lenses, re.M)
    return found.group(0) if found else ""


class BothReviewersCheckHowANamedClassIsBuilt(unittest.TestCase):
    """R136, AC248 (row 595)."""

    def test_the_reviewer_checks_the_constructor_arity_and_types_at_the_call_site_before_any_write(self):
        line_in(self, agent(self, "laravel-reviewer"), *PATTERNS, label=LABEL)

    def test_the_deep_reviewer_checks_the_constructor_arity_and_types_at_the_call_site_before_any_write(self):
        line_in(self, agent(self, "laravel-reviewer-deep"), *PATTERNS, label=LABEL)


class TheCheckersSecurityLensChecksHowANamedClassIsBuilt(unittest.TestCase):
    """R136, AC248 (row 595)."""

    def test_the_security_lens_checks_the_constructor_arity_and_types_at_the_call_site_before_any_write(self):
        lens = security_lens(self)
        self.assertTrue(lens, "agents/laravel-review-checker.md has no `- **security**` item in `## Lenses`")
        line_in(self, lens, *PATTERNS, label=LABEL)


if __name__ == "__main__":
    unittest.main()
