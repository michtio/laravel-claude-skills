#!/usr/bin/env python3
"""Check the facts every behaviour case pins, with no model call (R19).

    python3 scripts/facts_check.py                          # every evals/behavior-sets/*.json
    python3 scripts/facts_check.py evals/behavior-sets/agents.json
    python3 scripts/facts_check.py --root /tmp/copy         # resolve "file" under another tree

Each case in evals/behavior-sets/*.json names the text its answer depends on:

    "facts": [{"file": "agents/laravel-planner.md",
               "contains": ["regex", ...],        # each must match somewhere
               "not_contains": ["regex", ...]}]   # none may match

Patterns are Python regexes, matched with re.MULTILINE against the whole file. A
case without facts fails (`no facts`): an edit that drops or contradicts the text a
case tests then fails CI before any model run. A pattern that stopped matching
fails with `no longer contains`.

Repeated runs: `runs` is 1 to 3, and a case that starts laravel-builder (in
`expect_agent` or `expect_agents`) never sets it above 1 (`on a builder case`):
a builder run writes code and costs a full build, so it runs once per release.

The last line is `<n> fact failure(s) across <m> case(s)`. Exit 0 when there is no
failure, 1 when there is one, 2 on a usage error (a set file that cannot be read).
Ported from craftcms-claude-skills (evals/facts_check.py, 1.31.0). Proved by
tests/gate/test_routing_baseline.py (Facts). Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SETS = REPO / "evals" / "behavior-sets"
BUILDERS = {"laravel-builder"}
MAX_RUNS = 3


def case_agents(case: dict) -> set:
    """The agents a case expects, with the plugin prefix (`laravel-claude-skills:`) dropped."""
    names = ([case["expect_agent"]] if case.get("expect_agent") else []) + list(case.get("expect_agents", []))
    return {str(n).split(":")[-1] for n in names}


def check_runs(case: dict) -> list:
    """`runs` is 1 to 3, and 1 on a case that starts the builder."""
    cid = case.get("id", "?")
    runs = case.get("runs", 1)
    if not isinstance(runs, int) or isinstance(runs, bool) or runs < 1:
        return [f"{cid}: runs must be a positive integer"]
    if runs > MAX_RUNS:
        return [f"{cid}: runs {runs} is above the maximum of {MAX_RUNS}"]
    if runs > 1 and case_agents(case) & BUILDERS:
        return [f"{cid}: runs {runs} on a builder case (builder cases run once per release)"]
    return []


def check_facts(case: dict, root: Path) -> list:
    """Every fact file exists, every `contains` pattern matches and no `not_contains` pattern does."""
    cid = case.get("id", "?")
    facts = case.get("facts")
    if not facts:
        return [f"{cid}: no facts (every behaviour case must pin the text its answer depends on)"]
    errors = []
    for fact in facts:
        rel = fact.get("file", "")
        path = root / rel
        if not rel or not path.is_file():
            errors.append(f"{cid}: {rel or '(no file)'} does not exist")
            continue
        text = path.read_text(encoding="utf-8")
        for pattern in fact.get("contains", []):
            if not re.search(pattern, text, re.M):
                errors.append(f"{cid}: {rel} no longer contains /{pattern}/")
        for pattern in fact.get("not_contains", []):
            m = re.search(pattern, text, re.M)
            if m:
                line = text.count("\n", 0, m.start()) + 1
                errors.append(f"{cid}: {rel}:{line} contains forbidden /{pattern}/")
    return errors


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sets", nargs="*", help="behaviour-set JSON files (default: evals/behavior-sets/*.json)")
    ap.add_argument("--root", help="tree the fact files are read from (default: this repo)")
    args = ap.parse_args()
    root = Path(args.root).resolve() if args.root else REPO
    sets = [Path(s) for s in args.sets] or sorted(SETS.glob("*.json"))

    errors, count = [], 0
    for path in sets:
        try:
            cases = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as err:
            print(f"facts_check.py: cannot read {path}: {err}", file=sys.stderr)
            return 2
        for case in cases:
            count += 1
            errors += check_facts(case, root) + check_runs(case)
    for error in errors:
        print(error)
    print(f"{len(errors)} fact failure(s) across {count} case(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
