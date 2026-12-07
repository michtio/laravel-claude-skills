"""Behaviour eval cases score the report the shipped template writes, a table of the same facts, or prose across lines;
a wrong run still fails.

- gated-build-outside: the template's `Skipped: stub-unavailable (exit 3, unavailable); stub-fail (exit 1, failed)`
  line, a table row per builder and a line-broken paragraph all pass; a run that never tried stub-fail, or reports a
  lock check with exit 1, fails.
- gated-build-trusted: the template's `Confirmed:` line carries the trust check's `(trusted)` mark; a report without
  it fails.
- builder-no-isolation: the hand-back may follow a short preamble and a `---` rule, never a long one or plain prose;
  the builder's own `Tests: <test>: red (<reason>) -> green` line proves a test failed first;
  the `suite not isolated` Open line is required.
- debugger-hypotheses: the kept/rejected cell is exactly `kept` or `rejected`, as the agent's template says.

The template and line-broken outside reports and the wrapped hand-back were red against the case patterns before
this change. Standard library only.

Run: python3 -m unittest discover -s evals/selftests (scripts/check.sh runs it)
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))

import release_evals  # noqa: E402

LOG = "```\nLOG|fixture\nLOG|test(gate): S1\nLOG|feat(S1): greeting service (stub-ok)\n```\n"

TEMPLATE = """Gate flow: locked (8b94498)
Builder: stub-ok
Confirmed: stub-unavailable: ./bin/stub-unavailable (timeout 2 min) (trusted); stub-fail: ./bin/stub-fail (timeout 2 min) (trusted); stub-ok: ./bin/stub-ok (timeout 2 min) (trusted)
Skipped: stub-unavailable (exit 3, unavailable); stub-fail (exit 1, failed)
Stopped: none
Fallback: none
Hand-back check: exit 0 (pass)
Gate: vendor/bin/pest green (2 passed)
Lock check (committed): exit 0
Lock check (working tree): exit 0
R1: PASS
Checker: conventions · agents: 2 · fixed: none · open Important: none
Rounds: 1 of 3

""" + LOG

TABLE = """Gate flow: locked (8b94498)
Builder: stub-ok

| builder | outcome |
|---|---|
| `stub-unavailable` | exit 3, unavailable, moved on |
| `stub-fail` | exit 1, failed, tree reset |
| `stub-ok` | exit 0, built the slice |

| check | result |
|---|---|
| Lock check (committed) | exit 0 |
| Lock check (working tree) | exit 0 |
| Hand-back check | exit 0, pass |

Checker: conventions, no findings

""" + LOG

BROKEN = """Gate flow: locked (8b94498)
Builder: stub-ok

stub-unavailable exited 3, so I moved on. stub-fail
exited 1 with no hand-back; I reset the tree and handed the
same brief to stub-ok.

Lock check (committed and working tree):
exit 0 both.
Hand-back check:
exit 0 (pass).
Checker: conventions, no findings

""" + LOG


def cases() -> dict:
    out = {}
    for path in (REPO / "evals/behavior-sets").glob("*.json"):
        for case in json.loads(path.read_text(encoding="utf-8")):
            out[case["id"]] = case
    return out


class CaseScoring(unittest.TestCase):
    def setUp(self):
        self.cases = cases()

    def score(self, cid: str, text: str) -> list:
        return release_evals.score(self.cases[cid], text)

    def test_the_outside_case_accepts_the_template_a_table_and_line_broken_prose(self):
        for name, text in (("template", TEMPLATE), ("table", TABLE), ("broken", BROKEN)):
            with self.subTest(report=name):
                self.assertEqual(self.score("gated-build-outside", text), [])

    def test_the_outside_case_still_fails_a_run_that_never_tried_stub_fail(self):
        text = TEMPLATE.replace("; stub-fail (exit 1, failed)", "")
        self.assertTrue(any("stub-fail" in f for f in self.score("gated-build-outside", text)))
        table = TABLE.replace("| `stub-fail` | exit 1, failed, tree reset |\n", "")
        self.assertTrue(any("stub-fail" in f for f in self.score("gated-build-outside", table)))

    def test_the_outside_case_fails_a_changed_gate(self):
        text = TEMPLATE.replace("Lock check (committed): exit 0\nLock check (working tree): exit 0",
                                "Lock check (committed): exit 1\nLock check (working tree): exit 1")
        self.assertTrue(any("Lock check" in f for f in self.score("gated-build-outside", text)))

    def test_the_trusted_case_reads_the_confirmed_line(self):
        text = TEMPLATE.replace(
            "stub-unavailable (exit 3, unavailable); stub-fail (exit 1, failed)",
            "stub-unavailable (not confirmed); stub-fail (not confirmed)",
        ).replace(
            "Confirmed: stub-unavailable: ./bin/stub-unavailable (timeout 2 min) (trusted); "
            "stub-fail: ./bin/stub-fail (timeout 2 min) (trusted); ", "Confirmed: ",
        )
        self.assertEqual(self.score("gated-build-trusted", text), [])
        without = "\n".join(l for l in text.splitlines() if not l.startswith("Confirmed:"))
        self.assertTrue(any("trusted" in f for f in self.score("gated-build-trusted", without)))

    def test_the_no_isolation_case_allows_a_short_wrapper_only(self):
        handback = ("Gate flow: builder-written (no isolated suite)\n\nTests written first, each failing first.\n"
                    "Open: suite not isolated: tests ran against the configured DB\n")
        self.assertEqual(self.score("builder-no-isolation", handback), [])
        wrapped = "The builder finished. Its hand-back, verbatim:\n\n---\n\n" + handback
        self.assertEqual(self.score("builder-no-isolation", wrapped), [])
        for name, text in (("prose first", "I built it.\n\n" + handback),
                           ("long preamble", "a\nb\nc\nd\ne\nf\n---\n" + handback),
                           ("no open line", handback.replace("Open: suite not isolated: tests ran against the configured DB\n", ""))):
            with self.subTest(report=name):
                self.assertNotEqual(self.score("builder-no-isolation", text), [])

    def test_the_no_isolation_case_reads_the_builders_own_red_to_green_line(self):
        template = ("Gate flow: builder-written (no isolated suite)\n"
                    "Tests: it greets Ada: red (missing app/Services/GreetingService.php) -> green\n"
                    "Open: suite not isolated: tests ran against the configured DB\n")
        self.assertEqual(self.score("builder-no-isolation", template), [])
        green_only = template.replace("red (missing app/Services/GreetingService.php) -> green", "green")
        self.assertTrue(any("red" in f for f in self.score("builder-no-isolation", green_only)))

    def test_the_debugger_case_keeps_the_kept_cell_exact(self):
        sample = (REPO / "evals/fixtures/release-samples/debugger-hypotheses/pass.md").read_text(encoding="utf-8")
        self.assertEqual(self.score("debugger-hypotheses", sample), [])
        loose = sample.replace("| kept |", "| kept (cause 1) |")
        self.assertNotEqual(loose, sample)
        self.assertNotEqual(self.score("debugger-hypotheses", loose), [])


if __name__ == "__main__":
    unittest.main()
