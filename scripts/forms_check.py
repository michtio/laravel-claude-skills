#!/usr/bin/env python3
"""Fail when an issue form's skill or agent dropdown differs from the pack (R6).

    python3 scripts/forms_check.py [--root DIR]

Every dropdown in <root>/.github/ISSUE_TEMPLATE/*.yml (config.yml excepted) whose
label mentions "skill" must list exactly the pack's skills
(resources/boost/skills/*/), its agents (agents/*.md stems) and "other", one bare
name per "- " line, each once; and the learning form (learning.yml) must exist.

Exit 0 and one summary line when every form agrees; 1 printing one line per
problem (`<form> (<label>): missing <name>`, `unknown <name>`, `duplicate
entries`, `learning.yml: form is missing`); 2 on a usage error or when the root
has no .github/ISSUE_TEMPLATE directory. Ported from craftcms-claude-skills
(scripts/forms_check.py). Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def pack_names(root: Path) -> set:
    skills_dir = root / "resources" / "boost" / "skills"
    agents_dir = root / "agents"
    skills = {p.name for p in skills_dir.iterdir() if p.is_dir()} if skills_dir.is_dir() else set()
    agents = {p.stem for p in agents_dir.glob("*.md")} if agents_dir.is_dir() else set()
    return skills | agents | {"other"}


def skill_dropdowns(text: str):
    """Yield (label, options) for each dropdown whose label mentions skill."""
    for block in re.split(r"^\s*-\s+type:\s*", text, flags=re.M):
        if not block.startswith("dropdown"):
            continue
        label = re.search(r"label:\s*(.+)", block)
        if not label or "skill" not in label.group(1).lower():
            continue
        options, in_options = [], False
        for line in block.splitlines():
            if re.match(r"^\s*options:\s*$", line):
                in_options = True
            elif in_options:
                item = re.match(r"^\s*-\s+(.+?)\s*$", line)
                if not item:
                    break
                options.append(item.group(1).strip("\"'"))
        yield label.group(1).strip().strip("\"'"), options


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check the issue forms' skill and agent dropdowns.")
    parser.add_argument("--root", default=str(REPO), help="the pack root (default: this repository)")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    forms_dir = root / ".github" / "ISSUE_TEMPLATE"
    if not forms_dir.is_dir():
        print(f"forms_check: {forms_dir} is missing: the root has no .github/ISSUE_TEMPLATE directory", file=sys.stderr)
        return 2
    want = pack_names(root)
    forms = sorted(p for p in forms_dir.glob("*.yml") if p.name != "config.yml")
    problems = []
    for form in forms:
        for label, options in skill_dropdowns(form.read_text(encoding="utf-8")):
            have = set(options)
            problems += [f"{form.name} ({label}): missing {name}" for name in sorted(want - have)]
            problems += [f"{form.name} ({label}): unknown {name}" for name in sorted(have - want)]
            if len(options) != len(have):
                problems.append(f"{form.name} ({label}): duplicate entries")
    if not (forms_dir / "learning.yml").is_file():
        problems.append("learning.yml: form is missing")
    for problem in problems:
        print(problem)
    if problems:
        return 1
    print(f"forms_check: {len(forms)} form(s) list exactly the pack's {len(want) - 1} skills and agents, plus other")
    return 0


if __name__ == "__main__":
    sys.exit(main())
