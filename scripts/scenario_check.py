#!/usr/bin/env python3
"""Routing scenarios: realistic prompts, each run inside a fixture project (R20).

    python3 scripts/scenario_check.py                    # every scenario
    python3 scripts/scenario_check.py --only scenario-coupon-race
    python3 scripts/scenario_check.py --dry-run
    python3 scripts/scenario_check.py --changed [REF]    # only scenarios naming a skill whose listing changed since REF

A cheap routing smoke test for listing changes: one model call per scenario. Scenarios
live in evals/scenarios.json: [{"id", "cwd", "prompt", "expect_any": [skill, ...],
"expect_none": [skill, ...], "max_turns"}]. A scenario passes when expect_any is empty
or one of its skills loaded, and no skill in expect_none loaded.

With --changed (REF defaults to the last v* tag), prints `listings changed since <REF>:
<skills or none>` and keeps the scenarios whose expect_any or expect_none names a skill
whose listing (description, when_to_use, read by lexical_route.listing, the parser scripts/release_evals.py uses too) changed; a body or reference change keeps
none. A dry run prints `  <id>  expects ...` per scenario and calls no model.

Only the Skill tool is offered and each call stops at the routing decision: one turn
(a scenario may set "max_turns"). A usage-limit message stops the run at the first one:
`stopped at a usage limit`, exit 3. Exit 0 when every scenario passed, 1 otherwise, 2 on a
usage error (an unknown --only id, a --changed REF that names no commit).

Ported from craftcms-claude-skills (evals/scenario_check.py, 1.31.0). Proved by
tests/gate/test_release_evals.py (ScenarioSelection, UsageLimit). Python 3.9+, standard
library only.
"""
from __future__ import annotations

import argparse
import functools
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
from lexical_route import listing  # noqa: E402  (one listing parser for every tool)
from release_evals import EXIT_LIMIT, SKILLS, Runner, valid_ref  # noqa: E402

print = functools.partial(print, flush=True)  # noqa: A001  (stream results, not at exit)


def changed_skills(base: str) -> tuple:
    """Skills whose SKILL.md listing differs between `base` (default: the last v* tag) and the working tree."""
    def git(*a):
        return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True)
    base = base or git("describe", "--tags", "--abbrev=0", "--match", "v*").stdout.strip()
    out = set()
    for f in sorted((REPO / SKILLS).glob("*/SKILL.md")):
        old = git("show", f"{base}:{f.relative_to(REPO).as_posix()}")
        if not base or old.returncode or listing(old.stdout) != listing(f.read_text(encoding="utf-8")):
            out.add(f.parent.name)
    return base, out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="comma-separated scenario ids")
    ap.add_argument("--dry-run", action="store_true", help="list the scenarios; zero model calls")
    ap.add_argument("--changed", nargs="?", const="", metavar="REF",
                    help="only scenarios naming a skill whose listing changed since REF (default: the last v* tag)")
    ap.add_argument("--model", default=None)
    ap.add_argument("--claude-bin", default=None)
    args = ap.parse_args()

    scenarios = json.loads((REPO / "evals" / "scenarios.json").read_text(encoding="utf-8"))
    if args.only:
        wanted = [i for i in args.only.split(",") if i]
        unknown = sorted(set(wanted) - {s["id"] for s in scenarios})
        if unknown:
            ap.error(f"unknown scenario id(s): {', '.join(unknown)}")
        scenarios = [s for s in scenarios if s["id"] in set(wanted)]
    if args.changed is not None:
        if args.changed and not valid_ref(args.changed):
            ap.error(f"--changed {args.changed} names no commit")
        base, skills_changed = changed_skills(args.changed)
        print(f"listings changed since {base or '(no tag)'}: {', '.join(sorted(skills_changed)) or 'none'}")
        scenarios = [s for s in scenarios
                     if (set(s.get("expect_any", [])) | set(s.get("expect_none", []))) & skills_changed]
    print(f"{len(scenarios)} scenario(s), {len(scenarios)} model call(s)")
    if args.dry_run:
        for s in scenarios:
            none = f"; none of {', '.join(s['expect_none'])}" if s.get("expect_none") else ""
            anyof = f"expects any of {', '.join(s['expect_any'])}" if s.get("expect_any") else "expects no particular skill"
            print(f"  {s['id']:32} {anyof}{none}")
        return 0

    claude_bin = str(Path(args.claude_bin).resolve()) if args.claude_bin else (shutil.which("claude") or "claude")
    runner = Runner(claude_bin, args.model, 300, plugin_dir=True)
    failed = 0
    for index, s in enumerate(scenarios):
        _, skills, err, _ = runner.claude(s["prompt"], str(REPO / s["cwd"]), "Skill", s.get("max_turns", 1))
        if err:
            print(f"  ERROR {s['id']}: {err}")
            if err == "usage limit":
                print(f"{len(scenarios) - index - 1} scenario(s) not run | model calls: {runner.calls}")
                print("stopped at a usage limit: rerun after the reset")
                return EXIT_LIMIT
            failed += 1
            continue
        forbidden = set(s.get("expect_none", [])) & skills
        wanted = set(s.get("expect_any", []))
        ok = (not wanted or bool(wanted & skills)) and not forbidden
        failed += not ok
        why = f" (forbidden: {', '.join(sorted(forbidden))})" if forbidden else ""
        print(f"  {'PASS' if ok else 'FAIL'}  {s['id']:32} loaded: {', '.join(sorted(skills)) or 'none'}{why}")
    print(f"{len(scenarios) - failed}/{len(scenarios)} passed | model calls: {runner.calls}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
