"""A corrected testing note and a pitfall from a package's S3 and S11 rounds.

The Livewire note (S12k, row 409) told component code to check `$request->hasSession()` and fall back to the
`session()` store. That works around a test artefact: `Livewire::test()` sends its calls through
`withoutMiddleware()`, while the real Livewire update route always runs the `web` group, and under the harness the
store the fallback reaches is not even started, so a single-use link was spent into a session no request saves. The
note now says never to add a production fallback for it, and to start the session in the test or go through the
real update route.

The pitfall: a decoy branch that stands in for an issuance (an unknown subject, a disabled channel) answered 200
where the issuing branch, over its per-address limit, answers 429, so repeated requests told the branches apart. The
decoy answers as the issuing branch does: after its own writes it reads the same per-address limiter without another
hit and answers 429 with the same Retry-After. The gate pins the decision as phrases (the default answer, the
refusal, the never-200 rule), not only names (row 417's lesson).

Requirements R53 (AC100) and R54 (AC101); R1 and R2 for both (a Gap line, a source row). Gaps rows 413 and 419.
Contract: tests/S12l/CONTRACT.md, section 2.

The note counts when the first line of laravel-pitfalls/references/testing.md naming `Livewire::test()`,
`withoutMiddleware` and the session carries it (the line S12k's AC88 reads, which keeps `hasSession()`); the pitfall
when the first line over the references in file order naming a decoy and 429 carries it. Each file keeps its Gap
line and its section of the git-ignored internal-docs/pitfall-sources.md cites the row (checked where internal-docs/
exists).

Run: python3 -m unittest discover -s tests/gate -p 'test_pitfalls_livewire_sessions_and_decoy_throttles.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import TESTING, first_line, note, pitfall  # noqa: E402

LIVEWIRE = (r"Livewire::test\(", r"withoutMiddleware", r"\bsession\b")  # the line S12k's AC88 reads


class LivewireSessionIsATestArtefact(unittest.TestCase):
    """R53, AC100 (row 413): no production fallback for the session Livewire's test harness leaves out."""

    def test_the_livewire_note_starts_the_session_in_the_test_and_never_adds_a_production_fallback(self):
        found = first_line([TESTING], LIVEWIRE)
        self.assertIsNotNone(found, "laravel-pitfalls/references/testing.md has no line naming Livewire::test(), "
                                    "withoutMiddleware and the session (the S12k note)")
        line = found[1]
        self.assertRegex(line, r"(?i)\bweb\b.{0,20}\b(group|middleware)\b",
                         "the real Livewire update route runs the web group, so the missing session is a test artefact")
        self.assertRegex(line, r"(?i)\bnever\b.{0,80}\bfallback\b|\bno\b.{0,30}\bfallback\b",
                         "never add a production fallback for the missing session")
        self.assertRegex(line, r"(?i)\bproduction\b", "the refusal is about production code, not the test")
        self.assertRegex(line, r"->start\(\)", "the test starts the session itself (app('session.store')->start())")
        self.assertRegex(line, r"(?i)(real|actual) (Livewire )?update route|/livewire/update",
                         "or the test goes through the real update route")
        self.assertNotRegex(line, r"(?i)\bchecks? `?\$request->hasSession\(\)`?,? and falls? back",
                            "the S12k advice to check hasSession() and fall back to the session() store is gone")
        note(self, *LIVEWIRE, row=413, label="the corrected Livewire note")  # Gap line (R1), source row 413 (R2)


class DecoyMirrorsTheThrottleAnswer(unittest.TestCase):
    """R54, AC101 (row 419): a decoy branch answers 429 where the issuing branch would, from a read-only check."""

    def test_a_decoy_branch_answers_as_the_issuing_branch_including_its_throttle_refusal(self):
        line = pitfall(self, 419, r"\bdecoy\b", r"\b429\b",
                       label="a decoy branch that stands in for an issuance answers as the issuing branch does, 429 "
                             "from the per-address limit included")
        self.assertRegex(line, r"(?i)\bissu", "the decoy stands in for an issuance")
        self.assertRegex(line, r"(?i)\bper[- ](address|subject)\b", "the limit is the per-address (per-subject) one")
        self.assertRegex(line, r"(?i)\b(read-only|no (second |other |extra )?hit|without (a |another |an extra )?hit"
                               r"|never hits?|no `?hit\(\)`?)",
                         "the decoy reads the limiter without another hit")
        self.assertRegex(line, r"(?i)\bafter\b", "the read comes after the decoy's own writes")
        self.assertRegex(line, r"(availableIn\(|Retry-After)", "the refusal carries the same Retry-After")
        self.assertRegex(line, r"(?i)\b200\b", "the default: the decoy answers 200 under the limit, as the issuing branch")
        self.assertRegex(line, r"(?i)\b(same|as the issuing|mirrors?)\b", "the decoy's answer is the issuing branch's")
        self.assertRegex(line, r"(?i)\bnever\b.{0,80}\b200\b",
                         "the refusal phrase: never 200 where the issuing branch answers 429")


if __name__ == "__main__":
    unittest.main()
