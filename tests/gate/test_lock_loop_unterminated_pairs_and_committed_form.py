"""The documented `while read` lock loop fails closed on an unterminated last pair and checks the committed form too.

Each fenced `while read` loop in both reviewers and in the gated-build rules is run under zsh and /bin/bash in a
throwaway repository, as the portable-loop gate runs it:

- a changed gate file fed as the last pair, with no final newline, still exits nonzero and is named (a bare
  `while read` drops that line and passes);
- a gate file changed in a later commit, while the working tree holds the gate's content again, still exits nonzero:
  the loop runs both lock-check forms, not only the working-tree one.

Run: python3 -m unittest discover -s tests/gate -p 'test_lock_loop_unterminated_pairs_and_committed_form.py'
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_gate_amendment_severity_and_portable_lock_loop as portable  # noqa: E402

FIRST_FILE = portable.FIRST_FILE
SECOND_FILE = portable.SECOND_FILE


class TheLockLoopFailsClosed(portable.TheDocumentedLockLoopRunsUnderZshAndBash):
    """Reuses the portable-loop harness; the inherited checks run in their own module, not again here."""

    test_untouched_gate_files_exit_zero_in_each_shell = None
    test_a_changed_gate_file_exits_nonzero_and_is_named_in_each_shell = None
    test_a_change_committed_after_the_gate_commit_exits_nonzero_in_each_shell = None
    test_reading_no_pairs_exits_two_in_each_shell = None

    def test_a_changed_last_pair_without_a_final_newline_exits_nonzero_and_is_named(self):
        (self.repo / SECOND_FILE).write_text("beta, weakened\n", encoding="utf-8")
        pairs = self.pairs.rstrip("\n")

        def check(label, name, block, shell):
            run = self.run_loop(shell, block, pairs)
            self.assertNotEqual(run.returncode, 0, f"{label} under {name} passed a changed gate file fed as an "
                                                   f"unterminated last pair\n{run.stdout}{run.stderr}")
            self.assertIn(SECOND_FILE, run.stdout + run.stderr, f"{label} under {name} does not name the changed path")
        self.each(check)

    def test_a_later_commit_with_the_working_tree_back_at_the_gate_content_exits_nonzero(self):
        self.commit(FIRST_FILE, "alpha, weakened\n", "feat: touch a gate file")
        (self.repo / FIRST_FILE).write_text("alpha\n", encoding="utf-8")

        def check(label, name, block, shell):
            run = self.run_loop(shell, block, self.pairs)
            self.assertNotEqual(run.returncode, 0, f"{label} under {name} passed a gate file a later commit changed "
                                                   f"(working tree back at the gate content)\n{run.stdout}{run.stderr}")
            self.assertIn(FIRST_FILE, run.stdout + run.stderr, f"{label} under {name} does not name the changed path")
        self.each(check)


if __name__ == "__main__":
    unittest.main()
