"""Seven pitfalls and one register condition from two packages' S13, S14 and S21 rounds.

A throttle that counted a failure only after the check let every attempt of a parallel burst be checked before any
failure was counted, so guesses per window equalled the concurrency; its racer sent only wrong codes and stayed green
on the broken order. Events and a session end fired after a commit that had already removed the old state stranded the
caller when one threw (freshly generated one-time codes lost, a security setting turned off with no audit record).
`ddev composer test:<engine> -- --filter=X` passed the literal `--` to Pest and failed. `#[\\SensitiveParameter]` only
redacts frames of code you own, so a vendor call that receives a secret is a leak path in its trace. A Testbench test
can publish an app translation of a package. A test that carried cookies between requests with the clock frozen at an
old date lost every cookie. A QR library's writer defaults to error correction level L.

Requirement R79 (AC163 to AC170); R1 and R2 for each pitfall item, R13 for the register row. Gaps rows 463, 466, 471,
474, 475 and 476. Contract: tests/S12q/CONTRACT.md, section 2.

Each pitfall counts when the first line over the laravel-pitfalls references in file order naming its leading
patterns carries it; the reference keeps its Gap line and its section of the git-ignored
internal-docs/pitfall-sources.md cites the row (checked where internal-docs/ exists). The register row counts when
the `bacon/bacon-qr-code` row names the writer call, its default level and the explicit level, with a checked date.

Run: python3 -m unittest discover -s tests/gate -p 'test_pitfalls_throttle_reservations_post_commit_effects_engine_args_and_clocks.py'
"""
from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import assert_verdict, pitfall  # noqa: E402

# The register row's checked date: the day the finding was made (the slice's decision day).
CHECKED_ON = date(2026, 11, 30)


class ThrottlesReserveBeforeTheCheck(unittest.TestCase):
    """R79, AC163 (row 474): a throttle that guards a check reserves its slot atomically before it, never counts after."""

    def test_a_throttle_reserves_its_slot_atomically_before_the_check_and_gives_it_back_on_a_pass(self):
        line = pitfall(self, 474, r"\breserv", r"\bthrottl",
                       label="a throttle that guards a check reserves its slot atomically before the check and gives "
                             "it back on a pass; counting a failure after the check lets a burst through")
        self.assertRegex(line, r"(?i)\batomic", "the reservation is atomic")
        self.assertRegex(line, r"(?i)\bbefore the check\b", "reserved before the check")
        self.assertRegex(line, r"(?i)\b(gives?|giving|returns?|releases?)\b[^.;]{0,40}\bback\b|\bback\b[^.;]{0,40}\bon a pass\b",
                         "the slot is given back on a pass")
        self.assertRegex(line, r"(?i)\bpass", "the pass that gives the slot back")
        self.assertRegex(line, r"(?i)\bburst\b|\bconcurrency\b", "the parallel burst")
        self.assertRegex(line, r"(?i)\bguesses per window\b", "guesses per window equal the concurrency")
        self.assertRegex(line, r"(?i)\bnever\b[^.;]{0,40}\bcount\w*\b[^.;]{0,40}\bafter the check\b",
                         "the refusal: never count after the check")


class ThrottleRacersMixInACorrectCode(unittest.TestCase):
    """R79, AC164 (row 474): the racer mixes one correct code into a burst held past the limit."""

    def test_the_throttle_racer_mixes_one_correct_code_into_a_burst_held_past_the_limit(self):
        line = pitfall(self, 474, r"\bcorrect code\b", r"\bracers?\b",
                       label="a throttle racer mixes one correct code into a burst held past the limit and asserts it "
                             "answers throttled; a burst of wrong codes only stays green on the broken order")
        self.assertRegex(line, r"(?i)\bburst\b", "a burst")
        self.assertRegex(line, r"(?i)\bheld\b[^.;]{0,60}\blimit\b", "held past the limit")
        self.assertRegex(line, r"(?i)\bthrottled\b", "the correct code answers throttled")
        self.assertRegex(line, r"(?i)\bwrong codes?\b[^.;]{0,60}\bonly\b|\bonly\b[^.;]{0,40}\bwrong codes?\b",
                         "a burst of wrong codes only")
        self.assertRegex(line, r"(?i)\bgreen\b", "which stays green on the broken order")


class PostCommitSideEffectsAreContained(unittest.TestCase):
    """R79, AC165 (row 475): side effects after a commit that removed the old state are contained one by one."""

    def test_each_side_effect_after_the_commit_is_contained_and_gated_by_a_throwing_listener(self):
        line = pitfall(self, 475, r"\bcommit", r"\bthrowing listener\b",
                       label="side effects run after a commit that removed the old state (sync listeners, a session "
                             "end) are inside the all-or-nothing unit or contained so the call completes with a record; "
                             "the gate is one throwing listener per side effect")
        self.assertRegex(line, r"(?i)\bsync\b", "listeners that run sync")
        self.assertRegex(line, r"(?i)\bone-time codes?\b", "freshly generated one-time codes are lost")
        self.assertRegex(line, r"(?i)\bsession\b[^.;]{0,30}\bend|\bend\w*\b[^.;]{0,30}\bsession\b", "a session end")
        self.assertRegex(line, r"(?i)\baudit record\b", "a setting turned off with no audit record")
        self.assertRegex(line, r"(?i)\ball-or-nothing\b", "inside the all-or-nothing unit")
        self.assertRegex(line, r"(?i)\bcomplet\w*\b[^.;]{0,40}\brecord\b", "or completed with a record")
        self.assertRegex(line, r"(?i)\bone throwing listener\b[^.;]{0,60}\bside effect\b|\beach side effect\b|\bper side effect\b",
                         "one throwing listener per side effect")


class PerEngineScriptsPassExtraArguments(unittest.TestCase):
    """R79, AC166 (row 476): a per-engine composer script passes extra arguments to Pest, proven by a narrowed count."""

    def test_a_per_engine_script_is_proven_to_pass_filter_through_before_it_is_used(self):
        line = pitfall(self, 476, r"test:<engine>|per-engine composer script", r"\barguments?\b",
                       label="a per-engine composer script (test:<engine>) passes extra arguments to Pest, proven by "
                             "a filtered run whose Tests: count narrows, with vendor/bin/pest -c as the stated "
                             "fallback, never a silent one")
        self.assertIn("--filter", line, "the extra argument that proves it")
        self.assertIn("`--`", line, "the literal -- that reaches Pest")
        self.assertRegex(line, r"\bPest\b", "the runner that receives the arguments")
        self.assertIn("Tests:", line, "the count that narrows")
        self.assertRegex(line, r"(?i)\bprobe", "the form is chosen by a probe")
        self.assertIn("vendor/bin/pest -c", line, "the stated fallback")
        self.assertRegex(line, r"(?i)\bsilent\b", "the fallback is never silent")
        self.assertRegex(line, r"(?i)\bnever\b", "the refusal")


class SensitiveParameterStopsAtYourFrames(unittest.TestCase):
    """R79, AC167 (row 463): a vendor call that receives a secret is a leak path in its trace."""

    def test_a_vendor_call_that_receives_a_secret_is_a_trace_leak_path(self):
        line = pitfall(self, 463, r"SensitiveParameter", r"\bvendors?\b",
                       label="#[\\SensitiveParameter] redacts only frames of code you own, so a vendor call that "
                             "receives a secret is a leak path in its trace: catch and rethrow without the previous "
                             "exception, or accept and document the risk")
        self.assertRegex(line, r"(?i)\bframes?\b[^.;]{0,40}\byou own\b|\byou own\b", "frames of code you own")
        self.assertRegex(line, r"(?i)\bsecret\b", "the secret the vendor call receives")
        self.assertRegex(line, r"(?i)\btrace\b", "the trace that prints it")
        self.assertRegex(line, r"(?i)\brethrow\w*\b[^.;]{0,60}\bprevious\b|\bwithout\b[^.;]{0,30}\bprevious\b",
                         "catch and rethrow without the previous exception")
        self.assertRegex(line, r"(?i)\baccept\w*\b", "or accept the risk")
        self.assertRegex(line, r"(?i)\bdocument", "and document it")


class QrWriterDefaultsToLevelL(unittest.TestCase):
    """R79, AC168 (row 463): the register's bacon/bacon-qr-code row says the writer defaults to level L."""

    def test_the_bacon_row_names_the_default_level_and_the_explicit_one(self):
        cells = assert_verdict(self, "bacon/bacon-qr-code", ("use", "depends", "avoid", "conditional"),
                               r"writeString", r"(?i)\blevel L\b|\bL\b[^.;]{0,30}\bdefault|\bdefault\w*\b[^.;]{0,40}\bL\b",
                               r"ErrorCorrectionLevel::M\(\)", r"(?i)\bexplicit")
        self.assertGreaterEqual(date.fromisoformat(cells[4]), CHECKED_ON, "the row carries the date it was checked")


class PublishedTranslationsInTestbench(unittest.TestCase):
    """R79, AC169 (row 466): a Testbench test publishes an app translation of a package through the namespace override."""

    def test_a_published_translation_recipe_names_its_path_reset_cleanup_and_fallback(self):
        line = pitfall(self, 466, r"lang_path\('vendor/",
                       label="a Testbench test publishes an app translation at lang_path('vendor/<namespace>/<locale>/"
                             "<group>.php'), resets the translator's loaded lines, removes lang/vendor too, and knows a "
                             "missing locale falls back to app.fallback_locale, green by design")
        self.assertRegex(line, r"(?i)\bnamespace override\b|\boverride path\b", "Laravel's namespace override path")
        self.assertIn("setLoaded([])", line, "the translator reads loaded lines again")
        self.assertIn("lang/vendor", line, "the empty directory removed too")
        self.assertIn("fallback_locale", line, "a missing locale falls back")
        self.assertRegex(line, r"(?i)\bgreen by design\b", "which is green on any build")


class CookiesNeedAClockNearRealTime(unittest.TestCase):
    """R79, AC170 (row 471): a test that carries cookies freezes the clock near real time."""

    def test_a_cookie_carrying_test_freezes_the_clock_near_real_time(self):
        line = pitfall(self, 471, r"\b(frozen|freez\w*)\b", r"\bcookies?\b",
                       label="a test that carries cookies between requests freezes the clock near real time, never at "
                             "a fixed past date: response cookies expire relative to the frozen clock while "
                             "Cookie::isCleared() compares with the real time()")
        self.assertIn("isCleared()", line, "the check that compares with the real time")
        self.assertIn("time()", line, "the real time")
        self.assertRegex(line, r"(?i)\bguest\b", "every request after sign-in reads guest")
        self.assertRegex(line, r"(?i)\bnear real time\b", "the clock near real time")
        self.assertRegex(line, r"(?i)\bnever\b[^.;]{0,40}\bfixed\b", "the refusal: never a fixed past date")


if __name__ == "__main__":
    unittest.main()
