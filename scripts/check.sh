#!/bin/sh
# Every deterministic quality gate of the package, in one command. No model
# calls, no network. CI runs exactly this; run it before every commit that
# touches resources/boost/, agents/, scripts/ or evals/.
#
#   sh scripts/check.sh
#
# Ported from craftcms-claude-skills (bin/check.sh, 1.31.0). Gates (each prints
# one line; the run fails if any fails):
#   frontmatter    scripts/validate-skills.sh (YAML, name, description, listing cap, 12 KB body)
#   agent-budget   scripts/agent_budget.py (48 KB startup, checker 16 KB, agent caps <= 5,
#                  no Agent on checkers or the gate writer, none on a plain planner or
#                  reviewer (the deep reviewer orchestrates under its cap line), tinker, record-rule and
#                  write tools disallowed on read-only agents, no xhigh reviewers, every tools
#                  list keeps a tool Claude Code registers)
#   gap lines      scripts/check_pitfalls.py (every laravel-pitfalls reference carries
#                  "Gap: not covered by Boost" or "Gap: covered partly by Boost (<rule>)")
#   deny list      scripts/check_deny_list.py (no git-tracked file names a term from the
#                  git-ignored internal-docs/deny-list.txt; skipped when it is absent)
#   symbols        scripts/laravel_source.py check (every Illuminate class, facade, method,
#                  artisan command and config key the skills, guidelines and agents name exists in the
#                  pinned laravel/framework; index in scripts/data/, refreshed with network
#                  by scripts/refresh-laravel-data.sh, read here without it)
#   hand-back      scripts/handback_check.py (an outside builder's hand-back has every
#                  required line, the last one `Learnings:`; docs/brief-format.md)
#   changelog      scripts/highlights_check.py --entries (every section from 1.0.0 opens with a
#                  valid `### Highlights` block; entries in the Unreleased section and from 1.0.0
#                  follow the changelog rules: domain subheaders, one past-tense sentence ending in
#                  a period, no bold lead-in, no dash, at most 200 characters)
#   issue forms    scripts/forms_check.py (every .github/ISSUE_TEMPLATE dropdown whose label names a
#                  skill lists exactly resources/boost/skills/*/, agents/*.md and other; learning.yml exists)
#   lexical        scripts/lexical_route.py (BM25 of evals/trigger-sets against the skill
#                  listings, checked against evals/routing-baseline.json)
#   facts          scripts/facts_check.py (every behaviour case in evals/behavior-sets pins
#                  the text its answer depends on; builder cases run once)
#   release        scripts/release_evals.py with a stub claude that answers with a usage
#                  limit: the run must stop as an error (exit 3), never score a failure
# Each check must also FAIL on its bad fixture in evals/fixtures/; those negative
# tests run here too, so a check that silently stops checking turns CI red.
# Later slices append their gates.
#
# Requires: python3 (3.9+), ruby (validate-skills.sh), bash, POSIX sh.

set -u

repo=$(cd "$(dirname "$0")/.." && pwd)
cd "$repo" || exit 2

log=$(mktemp)
trap 'rm -f "$log"' EXIT
failed=0

# gate NAME COMMAND...: run, print ok/FAIL, show output on failure.
gate() {
    name=$1
    shift
    if "$@" >"$log" 2>&1; then
        printf 'ok    %s\n' "$name"
    else
        printf 'FAIL  %s\n' "$name"
        sed 's/^/      /' "$log"
        failed=1
    fi
}

# must_exit CODE NAME PATTERN COMMAND...: the command must exit CODE and its output
# must match PATTERN (a self-test). Checking the message, not only the exit code,
# keeps a crash from passing as a detected violation.
must_exit() {
    want=$1
    name=$2
    pattern=$3
    shift 3
    "$@" >"$log" 2>&1
    code=$?
    if [ "$code" -ne "$want" ]; then
        printf 'FAIL  %s (expected exit %s, got %s)\n' "$name" "$want" "$code"
        sed 's/^/      /' "$log"
        failed=1
    elif ! grep -qF -- "$pattern" "$log"; then
        printf 'FAIL  %s (output did not contain: %s)\n' "$name" "$pattern"
        sed 's/^/      /' "$log"
        failed=1
    else
        printf 'ok    %s\n' "$name"
    fi
}

# must_fail NAME PATTERN COMMAND...: the check must exit 1 (a detected violation).
must_fail() {
    must_exit 1 "$@"
}

# must_stop NAME PATTERN COMMAND...: the command must exit 3 (stopped at a usage limit, never a scored
# failure).
must_stop() {
    must_exit 3 "$@"
}

# The package itself.
gate      "frontmatter (resources/boost/skills)" bash scripts/validate-skills.sh
gate      "agent startup budget (48 KB; checker 16 KB; caps <= 5; read-only tool rules)" python3 scripts/agent_budget.py
gate      "symbols (resources/boost/skills, resources/boost/guidelines, agents) exist in laravel/framework $(cat scripts/data/laravel-source-tag.txt 2>/dev/null)" python3 scripts/laravel_source.py check resources/boost/skills resources/boost/guidelines agents
gate      "gap lines (every laravel-pitfalls reference names its Boost gap)" python3 scripts/check_pitfalls.py
gate      "deny list (published tree names no client, app, company or person; skipped without internal-docs/deny-list.txt)" python3 scripts/check_deny_list.py

# Self-tests: each check fails on its bad fixture, and passes on the valid one.
must_fail "agent self-test (Agent tool, no cap line)" "Agent tool without an 'At most N agents per run|review' line" python3 scripts/agent_budget.py --root evals/fixtures/agent-no-cap
must_fail "agent self-test (checker with Agent)" "must not have the Agent tool" python3 scripts/agent_budget.py --root evals/fixtures/agent-checker-with-agent
must_fail "agent self-test (gate writer with Agent)" "must not have the Agent tool" python3 scripts/agent_budget.py --root evals/fixtures/agent-gate-writer-with-agent
must_fail "agent self-test (cap 6)" "cap above 5" python3 scripts/agent_budget.py --root evals/fixtures/agent-cap-6
must_fail "agent self-test (read-only agent without tinker disallowed)" "must disallow mcp__laravel-boost__tinker" python3 scripts/agent_budget.py --root evals/fixtures/agent-readonly-tinker
must_fail "agent self-test (read-only agent without record-rule disallowed)" "must disallow mcp__laravel-boost__record-rule" python3 scripts/agent_budget.py --root evals/fixtures/agent-readonly-record-rule
must_fail "agent self-test (restricted Agent(...), no cap line)" "Agent tool without an 'At most N agents per run|review' line" python3 scripts/agent_budget.py --root evals/fixtures/agent-restricted-agent-no-cap
must_fail "agent self-test (Task(...) alias, no cap line)" "Agent tool without an 'At most N agents per run|review' line" python3 scripts/agent_budget.py --root evals/fixtures/agent-task-alias-no-cap
must_fail "agent self-test (column-0 block list, no cap line)" "Agent tool without an 'At most N agents per run|review' line" python3 scripts/agent_budget.py --root evals/fixtures/agent-column0-list-no-cap
must_fail "agent self-test (no tools line inherits Agent, no cap line)" "Agent tool without an 'At most N agents per run|review' line" python3 scripts/agent_budget.py --root evals/fixtures/agent-no-tools-no-cap
must_fail "agent self-test (checker inherits Agent)" "must not have the Agent tool" python3 scripts/agent_budget.py --root evals/fixtures/checker-inherits-agent
must_fail "agent self-test (planner inherits Agent)" "must disallow Agent" python3 scripts/agent_budget.py --root evals/fixtures/planner-inherits-agent
must_fail "agent self-test (no frontmatter)" "no frontmatter" python3 scripts/agent_budget.py --root evals/fixtures/agent-no-frontmatter
must_fail "agent self-test (checker by name: field)" "must not have the Agent tool" python3 scripts/agent_budget.py --root evals/fixtures/agent-name-field-checker
must_fail "agent self-test (quoted effort xhigh on a reviewer)" "reviewer agents use effort high, not xhigh" python3 scripts/agent_budget.py --root evals/fixtures/reviewer-effort-xhigh-quoted
must_fail "agent self-test (deep reviewer inherits Agent, no cap line)" "Agent tool without an 'At most N agents per run|review' line" python3 scripts/agent_budget.py --root evals/fixtures/agent-reviewer-deep-no-cap
must_fail "agent self-test (deep reviewer, cap 6)" "cap above 5" python3 scripts/agent_budget.py --root evals/fixtures/agent-reviewer-deep-cap-6
must_fail "agent self-test (plain reviewer with a cap line still inherits Agent)" "must disallow Agent" python3 scripts/agent_budget.py --root evals/fixtures/agent-reviewer-with-cap-line
must_fail "agent self-test (another *-reviewer-deep name is not exempt)" "must disallow Agent" python3 scripts/agent_budget.py --root evals/fixtures/agent-other-reviewer-deep
must_fail "agent self-test (debugger inherits Agent, no cap line)" "Agent tool without an 'At most N agents per run|review' line" python3 scripts/agent_budget.py --root evals/fixtures/agent-debugger-with-agent
must_fail "agent self-test (no tools line)" "needs a tools: line" python3 scripts/agent_budget.py --root evals/fixtures/agent-no-tools-line
must_fail "agent self-test (read-only agent with the Boost wildcard)" "must not list the Boost wildcard" python3 scripts/agent_budget.py --root evals/fixtures/agent-readonly-boost-wildcard
must_fail "agent self-test (unproven MCP prefix form)" "unproven MCP form" python3 scripts/agent_budget.py --root evals/fixtures/agent-unproven-mcp-form
must_fail "agent self-test (tools list with no registered tool)" "no registered tool in tools:" python3 scripts/agent_budget.py --root evals/fixtures/agent-unregistered-tools
gate      "agent rules pass on evals/fixtures/agent-reviewer-deep-orchestrator (cap 5)" python3 scripts/agent_budget.py --root evals/fixtures/agent-reviewer-deep-orchestrator
gate      "agent rules pass on evals/fixtures/agent-debugger-valid (cap 0)" python3 scripts/agent_budget.py --root evals/fixtures/agent-debugger-valid
must_fail "skill self-test (body over 12 KB)" "max 12288" bash scripts/validate-skills.sh --root evals/fixtures/skill-body-over-12kb
must_fail "skill self-test (listing over 1300)" "max 1300" bash scripts/validate-skills.sh --root evals/fixtures/skill-listing-over-1300
must_fail "symbol self-test (missing facade method)" "Illuminate\\Support\\Facades\\DB::transactional() not found" python3 scripts/laravel_source.py check evals/fixtures/symbol-missing-method
must_fail "symbol self-test (missing class)" "Illuminate\\Support\\Facades\\Transactor not found" python3 scripts/laravel_source.py check evals/fixtures/symbol-missing-class
must_fail "symbol self-test (missing artisan command)" "artisan queue:explode not found" python3 scripts/laravel_source.py check evals/fixtures/symbol-missing-command
gate      "symbols pass on evals/fixtures/symbol-valid" python3 scripts/laravel_source.py check evals/fixtures/symbol-valid
must_fail "pitfall self-test (reference without a gap line)" "no gap line" python3 scripts/check_pitfalls.py --root evals/fixtures/pitfall-no-gap
must_fail "pitfall self-test (covered partly, no Boost rule named)" "names no Boost rule" python3 scripts/check_pitfalls.py --root evals/fixtures/pitfall-partly-no-rule
gate      "pitfall rules pass on evals/fixtures/pitfall-valid" python3 scripts/check_pitfalls.py --root evals/fixtures/pitfall-valid
# Deny-list self-test: a throwaway tree whose one file names its one term.
deny_fixture=$(mktemp -d)
trap 'rm -f "$log"; rm -rf "$deny_fixture"' EXIT
printf 'placeholder-client-name\n' > "$deny_fixture/deny-list.txt"
printf 'Built for Placeholder-Client-Name.\n' > "$deny_fixture/README.md"
must_fail "deny-list self-test (published file names a deny-listed term)" "names a deny-listed term" python3 scripts/check_deny_list.py --root "$deny_fixture" --list "$deny_fixture/deny-list.txt"
gate      "hand-back checker passes on evals/fixtures/handback/complete.md" python3 scripts/handback_check.py --brief evals/fixtures/handback/brief.md evals/fixtures/handback/complete.md
must_fail "hand-back self-test (no working-tree lock line)" "missing line: Lock check (working tree)" python3 scripts/handback_check.py --brief evals/fixtures/handback/brief.md evals/fixtures/handback/missing-lock-line.md
grep -v '^Learnings:' evals/fixtures/handback/complete.md > "$deny_fixture/no-learnings.md"
must_fail "hand-back self-test (no Learnings line)" "missing line: Learnings" python3 scripts/handback_check.py --brief evals/fixtures/handback/brief.md "$deny_fixture/no-learnings.md"

# Changelog (R17, R19): Highlights blocks and entry rules, and their self-tests on the LL1 fixtures.
gate      "changelog (Highlights blocks and entry rules in CHANGELOG.md)" python3 scripts/highlights_check.py --entries CHANGELOG.md
gate      "changelog rules pass on tests/gate/fixtures/ll1/changelog-valid.md" python3 scripts/highlights_check.py --entries tests/gate/fixtures/ll1/changelog-valid.md
must_fail "changelog self-test (five Highlights bullets)" "5 bullets (1 to 4 allowed)" python3 scripts/highlights_check.py tests/gate/fixtures/ll1/changelog-invalid-highlights.md
must_fail "changelog self-test (verb subheader, bold lead-in, no final period)" "1.0.0: verb-subheader:" python3 scripts/highlights_check.py --entries tests/gate/fixtures/ll1/changelog-invalid-entries.md
# Issue forms (R6): every skill and agent dropdown lists exactly the pack, and its self-test.
gate      "issue forms (every skill and agent dropdown lists exactly the pack, plus other)" python3 scripts/forms_check.py
must_fail "forms self-test (a skill missing from the dropdown)" "missing zz-unlisted-skill" python3 scripts/forms_check.py --root evals/fixtures/forms-stale
# Learning queue scrub, roadmap matching and the update notice's runner, prerelease and asked-once cases beyond the locked gate's shapes (evals/selftests).
gate      "learning queue, roadmap and update notice self-tests (evals/selftests)" python3 -m unittest discover -s evals/selftests
gate      "agent rules pass on evals/fixtures/valid" python3 scripts/agent_budget.py --root evals/fixtures/valid
gate      "skill rules pass on evals/fixtures/valid" bash scripts/validate-skills.sh --root evals/fixtures/valid

# Evals (S11): the lexical routing baseline, the facts every behaviour case pins, and the release
# runner's usage-limit stop. No model call: the release line runs the stub claude-limit.
gate      "lexical routing (trigger queries hold their ranks in evals/routing-baseline.json)" python3 scripts/lexical_route.py
must_fail "lexical self-test (a listing flooded with its siblings' text)" "routing regression" python3 scripts/lexical_route.py --self-test
gate      "facts (every behaviour case pins the text its answer depends on)" python3 scripts/facts_check.py
must_fail "facts self-test (builder case with runs 2)" "on a builder case" python3 scripts/facts_check.py evals/fixtures/facts/builder-runs-2.json
must_fail "facts self-test (case with no facts)" "no facts" python3 scripts/facts_check.py evals/fixtures/facts/no-facts.json
must_fail "facts self-test (pattern gone from its file)" "no longer contains" python3 scripts/facts_check.py evals/fixtures/facts/stale-fact.json
must_stop "release evals self-test (a usage limit stops the run as an error, exit 3)" "stopped at a usage limit" \
    python3 scripts/release_evals.py --only planner-avoid-verdict --workers 1 --retries 1 --no-cache \
    --claude-bin evals/fixtures/stub-claude/claude-limit

if [ "$failed" -ne 0 ]; then
    echo "check.sh: FAILED"
    exit 1
fi
echo "check.sh: all gates passed"
