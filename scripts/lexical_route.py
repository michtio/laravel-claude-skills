#!/usr/bin/env python3
"""Lexical routing check: BM25 of every trigger query against every skill listing (R19).

    python3 scripts/lexical_route.py                  # check against evals/routing-baseline.json
    python3 scripts/lexical_route.py --baseline       # rewrite the baseline (review the diff)
    python3 scripts/lexical_route.py --report         # recall per skill, no check
    python3 scripts/lexical_route.py --listings DIR   # read DIR/<skill>/SKILL.md instead
    python3 scripts/lexical_route.py --self-test      # must exit 1: proves the check bites

No model calls. A model routes on far more than shared words, so this is a proxy,
but a stable one: a listing edit that drops the words a query needs, or one that
floods a listing with a sibling's vocabulary, shows up here before any release run.

Listing = `description` + " - " + `when_to_use` from resources/boost/skills/<skill>/SKILL.md,
the text the skill listing shows. Queries come from evals/trigger-sets/<skill>.json,
`{"query", "should_trigger"}`; a negative is a near miss that belongs to a sibling.

Against the baseline:
  - a positive (should_trigger: true) fails when its own skill ranks worse than
    max(baseline rank, TOP), printed `<skill>: positive ranks #<n> ...`;
  - a negative fails when its skill newly ranks #1, printed `<skill>: negative now ranks #1 ...`.

TOP is 1 for this pack and grows to at most 3 as skills are added (one step per four
skills). The Craft pack allows 3; with three skills every rank is at most 3, so that
allowance could never fail (gaps log row 265). Last line: `<n> routing regression(s); ...`.
Exit 0 with none, 1 with any, 2 on a usage error.

Ported from craftcms-claude-skills (evals/lexical_route.py, 1.31.0). Proved by
tests/gate/test_routing_baseline.py (LexicalBaseline). Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILLS = REPO / "resources" / "boost" / "skills"
TRIGGERS = REPO / "evals" / "trigger-sets"
BASELINE = REPO / "evals" / "routing-baseline.json"
K1, B = 1.2, 0.75
# The skill whose listing --self-test floods with every sibling's listing.
SELF_TEST_SKILL = "laravel-gated-build"
SELF_TEST_FLOOD = 3

STOP = set("""a an and are as at be but by can do does for from how i if in into is it its my
not of on or our so that the their them then there these this to use used using via was we what
when where which while who why will with you your laravel don't""".split())


def tokens(text: str) -> list:
    """Lower-cased words; dotted, dashed and slashed words also count by their parts; a plural s dropped."""
    out = []
    for t in re.findall(r"[a-z0-9][a-z0-9_.\-/:]*[a-z0-9]|[a-z0-9]", text.lower()):
        parts = [t] + (re.split(r"[._\-/:]", t) if re.search(r"[._\-/:]", t) else [])
        for p in parts:
            if not p or p in STOP:
                continue
            if len(p) > 4 and p.endswith("s") and not p.endswith("ss"):
                p = p[:-1]
            out.append(p)
    return out


def frontmatter_value(text: str, key: str) -> str:
    """One scalar frontmatter value, unquoted."""
    m = re.search(rf"^{key}:\s*(.*)$", text, re.M)
    if not m:
        return ""
    raw = m.group(1).strip()
    if raw.startswith('"'):
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return raw.strip('"')
    return raw.strip("'")


def listing(text: str) -> tuple:
    """The listing fields of a SKILL.md, (description, when_to_use): the one parser the routing and eval tools share."""
    head = text.split("\n---", 1)[0]
    return frontmatter_value(head, "description"), frontmatter_value(head, "when_to_use")


def listing_of(text: str) -> str:
    """The listing of a SKILL.md: description, then ` - ` and when_to_use when it has one."""
    desc, when = listing(text)
    return desc + (" - " + when if when else "")


def listings(root: Path) -> dict:
    return {md.parent.name: listing_of(md.read_text(encoding="utf-8")) for md in sorted(root.glob("*/SKILL.md"))}


def allowance(skill_count: int) -> int:
    """The rank a positive may fall to when its baseline is better: below the skill count, so it bites."""
    return max(1, min(3, skill_count // 4))


class BM25:
    def __init__(self, docs: dict):
        self.names = list(docs)
        self.tf = {n: Counter(tokens(d)) for n, d in docs.items()}
        self.len = {n: sum(c.values()) for n, c in self.tf.items()}
        self.avg = (sum(self.len.values()) / len(self.len)) or 1.0
        df = Counter(t for c in self.tf.values() for t in c)
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def rank(self, query: str) -> list:
        q = set(tokens(query))
        scores = {}
        for name in self.names:
            tf, dl, s = self.tf[name], self.len[name], 0.0
            for t in q:
                f = tf.get(t, 0)
                if f:
                    s += self.idf[t] * f * (K1 + 1) / (f + K1 * (1 - B + B * dl / self.avg))
            scores[name] = s
        return sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))


def evaluate(docs: dict) -> dict:
    """Every trigger query of a listed skill: its skill's rank and the top skill."""
    bm = BM25(docs)
    result = {}
    for path in sorted(TRIGGERS.glob("*.json")):
        skill = path.stem
        if skill not in docs:
            continue
        for case in json.loads(path.read_text(encoding="utf-8")):
            ranked = [n for n, _ in bm.rank(case["query"])]
            result[f"{skill}\t{case['query']}"] = {"skill": skill, "positive": bool(case["should_trigger"]),
                                                    "rank": ranked.index(skill) + 1, "top": ranked[0]}
    return result


def regressions(now: dict, base: dict, top: int) -> list:
    failures = []
    for key, r in sorted(now.items()):
        b = base.get(key)
        skill, query = key.split("\t", 1)
        if r["positive"]:
            limit = max(b["rank"] if b else top, top)
            if r["rank"] > limit:
                failures.append(f"{skill}: positive ranks #{r['rank']} (allowed #{limit}, top is {r['top']}): {query}")
        elif r["rank"] == 1 and (b is None or b["rank"] != 1):
            failures.append(f"{skill}: negative now ranks #1 (new collision): {query}")
    return failures


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--baseline", action="store_true", help="rewrite evals/routing-baseline.json")
    mode.add_argument("--report", action="store_true", help="print recall per skill, no check")
    mode.add_argument("--self-test", action="store_true",
                      help=f"flood the {SELF_TEST_SKILL} listing with its siblings' text; the check must fail")
    ap.add_argument("--listings", help="directory holding <skill>/SKILL.md (default: resources/boost/skills)")
    args = ap.parse_args()
    root = Path(args.listings).resolve() if args.listings else SKILLS
    docs = listings(root)
    if not docs:
        print(f"lexical_route.py: no <skill>/SKILL.md under {root}", file=sys.stderr)
        return 2
    if args.self_test:
        if SELF_TEST_SKILL not in docs:
            print(f"lexical_route.py: --self-test needs the {SELF_TEST_SKILL} listing", file=sys.stderr)
            return 2
        # Repeated because each skill added lowers the check's sensitivity: more siblings lower the idf of the shared terms, so one pass of their text no longer outranks a skill's own positives.
        docs[SELF_TEST_SKILL] += (" " + " ".join(text for name, text in docs.items() if name != SELF_TEST_SKILL)) * SELF_TEST_FLOOD
    top = allowance(len(docs))
    now = evaluate(docs)

    per = {}
    for r in now.values():
        if r["positive"]:
            p = per.setdefault(r["skill"], [0, 0, 0])
            p[0] += 1
            p[1] += r["rank"] == 1
            p[2] += r["rank"] <= 3
    pos = sum(p[0] for p in per.values())
    r1, r3 = sum(p[1] for p in per.values()), sum(p[2] for p in per.values())

    if args.report or args.baseline:
        for skill, (n, a, b) in sorted(per.items()):
            print(f"{skill:26} recall@1 {a:2}/{n:<2}  recall@3 {b:2}/{n}")
    if args.baseline:
        BASELINE.write_text(json.dumps({k: {"rank": v["rank"], "top": v["top"]} for k, v in sorted(now.items())},
                                       indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"baseline written: {len(now)} queries, recall@1 {r1}/{pos}, recall@3 {r3}/{pos}")
        return 0
    if args.report:
        print(f"total recall@1 {r1}/{pos}, recall@3 {r3}/{pos} (allowance #{top})")
        return 0

    try:
        base = json.loads(BASELINE.read_text(encoding="utf-8")) if BASELINE.exists() else {}
    except ValueError as err:
        print(f"lexical_route.py: {BASELINE} is not valid JSON: {err}", file=sys.stderr)
        return 2
    failures = regressions(now, base, top)
    for f in failures:
        print(f)
    print(f"{len(failures)} routing regression(s); recall@1 {r1}/{pos}, recall@3 {r3}/{pos} (lexical, allowance #{top})")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
