"""Pitfall from a package's engine-matrix gate: a per-engine test run that sets `DB_CONNECTION` in the process
environment is silently overridden by the suite's PHPUnit pins. PHPUnit writes a `<server>` pin into `$_SERVER`
unconditionally and Laravel's env repository reads `$_SERVER` first, so the pin beats the process environment; a
forced `<env>` pin only reaches `putenv()` and `$_ENV`, so it loses to a variable the process already carries. On
DDEV the web container carries `DB_HOST=db` (a `web_environment` entry, which the setup itself writes for a package
on the DDEV test database), so a run that names only another engine reaches DDEV's own database and passes.

Requirement R45 (AC79, AC80); R1 and R2 for the item (a Gap line, a source row). Gaps row 398.
Contract: tests/S12j/CONTRACT.md, section 4.

Each item counts when one paragraph or bullet of a laravel-pitfalls reference carries it by its operative words (the
first such line over the references in file order, testing.md included), the reference keeps its Gap line, and the
reference's section of the git-ignored internal-docs/pitfall-sources.md cites the row (checked where internal-docs/
exists).

Run: python3 -m unittest discover -s tests/gate -p 'test_pitfalls_phpunit_server_pins_and_engine_runs.py'
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_content import pitfall  # noqa: E402


class ServerPinsBeatTheProcessEnvironment(unittest.TestCase):
    """R45, AC79 (row 398): a `<server>` pin beats the process env, a forced `<env>` pin loses to it."""

    def test_a_server_pin_overrides_a_per_engine_run_and_a_forced_env_pin_loses_to_the_process(self):
        line = pitfall(self, 398, r"<server\b", r"\$_SERVER", r"<env\b",
                       label="a <server> pin is written into $_SERVER, which Laravel reads first, so it beats the "
                             "process env, while a forced <env> pin loses to it")
        self.assertRegex(line, r"(?i)\bforce", "the forced <env> pin is named")
        self.assertRegex(line, r"(?i)\b(process|shell) env", "the process environment is named")
        self.assertRegex(line, r"DB_CONNECTION", "the per-engine run sets DB_CONNECTION")
        self.assertRegex(line, r"(?i)\b(per[ -]engine|each engine|engine matrix|another engine)\b",
                         "the trap hits a per-engine run")
        self.assertRegex(line, r"(?i)\b(drop|remov)", "the fix drops the <server> pin for the variable a run moves")
        self.assertRegex(line, r"(?i)\b(un|non-|not )forced\b",
                         "the fix keeps an unforced <env> pin, which the process env wins over")
        self.assertRegex(line, r"(?<![\w-])-c\b|--configuration\b",
                         "or each engine runs with its own PHPUnit configuration (-c)")


class DdevHostReachesItsOwnDatabase(unittest.TestCase):
    """R45, AC80 (row 398): DDEV sets DB_HOST=db, so an engine run must also set a host its service answers to."""

    def test_an_engine_run_on_ddev_sets_a_host_its_service_answers_to_and_checks_the_server(self):
        line = pitfall(self, 398, r"\bDB_HOST\b", r"\bDDEV\b", r"\b(sidecar|service)s?\b", r"\bengine",
                       label="DDEV sets DB_HOST=db, so a run that names only another engine reaches DDEV's own "
                             "database and passes; set a DB_HOST the engine's service answers to")
        self.assertRegex(line, r"DB_HOST=db\b", "DDEV's own host is named")
        self.assertRegex(line, r"(?i)\bdriver\b", "the driver the run uses is checked")
        self.assertRegex(line, r"(?i)\bversion\(\)", "a runtime test reads the server's version()")


if __name__ == "__main__":
    unittest.main()
