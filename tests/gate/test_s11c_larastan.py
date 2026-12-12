"""The pack's own src/ is type-checked by Larastan at level 8, with nothing hidden.

Slice S11c (plan.md, "S11c: Consolidation before release"): `phpstan.neon.dist` analyses `src/` at level 8
(as an auth package), with no baseline file and no ignore that hides a real error, and CI runs it. The builder writes
the config and fixes the errors; this gate only pins its shape. Running `ddev exec vendor/bin/phpstan analyse`
is the slice's own verification step, not part of this unit gate (no DDEV here).

- the file exists at the repo root;
- `level: 8`;
- `src` is among the analysed paths;
- no include names a baseline (`phpstan-baseline.neon` or any `*baseline*`), and no baseline file sits at the
  root;
- no `ignoreErrors` key;
- a CI step runs `vendor/bin/phpstan analyse` on this config (no `-c`, or `-c phpstan.neon.dist`).
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
CONFIG = REPO / "phpstan.neon.dist"
CI = REPO / ".github/workflows/ci.yml"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def code(text: str) -> str:
    """The NEON text without comments, so a comment naming a key does not count."""
    return "\n".join(re.sub(r"(^|\s)#.*$", "", line) for line in text.splitlines())


class LarastanConfig(unittest.TestCase):
    def config(self) -> str:
        self.assertTrue(CONFIG.is_file(), "phpstan.neon.dist is missing at the repo root")
        return code(read(CONFIG))

    def test_the_config_sets_level_8(self):
        self.assertRegex(self.config(), re.compile(r"^\s*level:\s*8\s*$", re.M), "phpstan.neon.dist does not set level: 8")

    def test_the_config_analyses_src(self):
        text = self.config()
        block = re.search(r"^(\s*)paths:\s*\n((?:\1\s+-.*\n?)+)", text, re.M)
        inline = re.search(r"^\s*paths:\s*\[([^\]]*)\]", text, re.M)
        items = block.group(2) if block else (inline.group(1) if inline else "")
        self.assertRegex(items, r"(^|[\s\-\[,'\"])(\./)?src/?['\"]?(\s|,|$)", "phpstan.neon.dist does not analyse src/")

    def test_no_baseline_is_included_or_present(self):
        self.assertNotRegex(self.config(), re.compile(r"baseline", re.I), "phpstan.neon.dist names a baseline")
        self.assertEqual(sorted(p.name for p in REPO.glob("*baseline*")), [], "a baseline file sits at the repo root")

    def test_no_error_is_ignored(self):
        self.assertNotIn("ignoreErrors", self.config(), "phpstan.neon.dist has an ignoreErrors key")

    def test_ci_runs_larastan_on_this_config(self):
        steps = [line for line in read(CI).splitlines() if re.search(r"vendor/bin/phpstan\s+analyse", line)]
        ours = [s for s in steps if not re.search(r"(-c|--configuration)[ =]", s) or re.search(r"(-c|--configuration)[ =]\s*phpstan\.neon\.dist\b", s)]
        self.assertTrue(ours, "ci.yml has no step running vendor/bin/phpstan analyse on phpstan.neon.dist")


if __name__ == "__main__":
    unittest.main()
