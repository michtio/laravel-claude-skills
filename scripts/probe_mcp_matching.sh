#!/usr/bin/env bash
# Probes how Claude Code matches MCP server names (context-optimisation R10, AC12).
#
# Runs headless `claude -p` sessions under the normal login, configured ONLY by flags
# (--mcp-config + --strict-mcp-config, --settings, --plugin-dir, --agent) and a throwaway
# fixture project under the system temp dir, removed on exit. It never writes to ~/.claude,
# ~/.claude.json, any CLAUDE_CONFIG_DIR or any file outside that temp dir.
#
# Usage: scripts/probe_mcp_matching.sh [claude-binary]   (default /opt/homebrew/bin/claude)
# Output: one block per probe: the command, the relevant tool or server names from the
# stream's init event, and what was seen. Cost: one short haiku turn per probe.
# The connector probes only observe init-event names; no connector tool is ever called.
set -u

CLAUDE="${1:-/opt/homebrew/bin/claude}"
T="$(mktemp -d "${TMPDIR:-/tmp}/mcp-probe.XXXXXX")" || exit 1
trap 'rm -rf "$T"' EXIT INT TERM

PROMPT='Reply OK. Use no tools.'
FIX="$T/project"          # fixture project (cwd of every probe)
PLUG="$T/plugin"          # fixture plugin named "probe" with a chrome-devtools server
mkdir -p "$FIX/.claude/agents" "$PLUG/.claude-plugin"

# --- stub stdio MCP server: initialize + tools/list, one tool named ping -----------------
cat > "$T/stub.py" <<'PY'
import json, sys
for line in sys.stdin:
    try:
        m = json.loads(line)
    except ValueError:
        continue
    i, method = m.get("id"), m.get("method")
    if i is None:
        continue
    if method == "initialize":
        r = {"protocolVersion": m["params"].get("protocolVersion", "2025-06-18"),
             "capabilities": {"tools": {}}, "serverInfo": {"name": "stub", "version": "0"}}
    elif method == "tools/list":
        r = {"tools": [{"name": "ping", "description": "stub",
                        "inputSchema": {"type": "object", "properties": {}}}]}
    else:
        r = {}
    print(json.dumps({"jsonrpc": "2.0", "id": i, "result": r}), flush=True)
PY
STUB="python3 $T/stub.py"

cat > "$T/mcp.json" <<JSON
{"mcpServers":{
 "chrome-devtools-isolated":{"command":"python3","args":["$T/stub.py"]},
 "chrome-devtools-signed-in":{"command":"python3","args":["$T/stub.py"]}}}
JSON

cat > "$PLUG/.claude-plugin/plugin.json" <<'JSON'
{"name":"probe","version":"0.0.1","description":"fixture"}
JSON
cat > "$PLUG/.mcp.json" <<JSON
{"mcpServers":{"chrome-devtools":{"command":"python3","args":["$T/stub.py"]}}}
JSON

# --- helpers -----------------------------------------------------------------------------
# summarize <regex>: read a stream on stdin, print the init event's tool names matching the
# regex and the status of servers whose name matches it.
summarize() {
  python3 -c '
import sys, json, re
rx = re.compile(sys.argv[1])
seen = False
for l in sys.stdin:
    try: e = json.loads(l)
    except ValueError: continue
    if e.get("type") == "system" and e.get("subtype") == "init":
        seen = True
        tools = sorted(t for t in e.get("tools", []) if rx.search(t))
        srv = sorted("%s=%s" % (s["name"], s["status"]) for s in e.get("mcp_servers", []) if rx.search(s["name"]))
        print("  tools: " + (", ".join(tools) if tools else "(none)"))
        print("  servers: " + (", ".join(srv) if srv else "(none)"))
if not seen: print("  (no init event: run errored)")
' "$1"
}

# run <label> <regex> <claude args...>: one probe, cwd = fixture project.
run() {
  label="$1"; rx="$2"; shift 2
  echo "== $label"
  echo "  cmd: cd <fixture> && claude -p \"$PROMPT\" --model haiku --output-format stream-json --verbose $*"
  ( cd "$FIX" && "$CLAUDE" -p "$PROMPT" --model haiku --output-format stream-json --verbose "$@" 2>&1 ) | summarize "$rx"
}

echo "Claude Code: $("$CLAUDE" --version)"
echo

# --- 1. tools entries: the main thread takes the agent's tool list (--agent) -------------
BASE="--mcp-config $T/mcp.json --strict-mcp-config --plugin-dir $PLUG"
agent() { # agent <name> <tools entry>
  printf -- '---\nname: %s\ndescription: probe\ntools: Read, %s\n---\nProbe agent.\n' "$1" "$2" > "$FIX/.claude/agents/$1.md"
}
agent t-exact  'mcp__chrome-devtools-isolated__*'
agent t-prefix 'mcp__chrome-devtools*'
agent t-bare   'mcp__chrome-devtools'
agent t-plugin 'mcp__plugin_probe_chrome-devtools__*'
agent t-none   'Grep'
for n in none exact prefix bare; do
  # shellcheck disable=SC2086
  run "tools probe: $n" 'chrome-devtools|plugin_probe' $BASE --agent "t-$n"
done
# --strict-mcp-config also drops plugin servers (seen in the first run), so the plugin
# probes run without it; the account's own servers then load too, hence the narrow regex.
PBASE="--plugin-dir $PLUG"
run "tools probe: plugin" 'plugin_probe|plugin:probe' $PBASE --agent t-plugin
run "tools probe: plugin, agent without the entry (control)" 'plugin_probe|plugin:probe' $PBASE --agent t-none
run "tools probe: plugin, no agent restriction (baseline)" 'plugin_probe|plugin:probe' $PBASE

# --- 2. deniedMcpServers serverName: bare key vs plugin-qualified (--settings file) -------
echo '{"deniedMcpServers":[{"serverName":"chrome-devtools"}]}' > "$T/deny-bare.json"
echo '{"deniedMcpServers":[{"serverName":"plugin:probe:chrome-devtools"}]}' > "$T/deny-qual.json"
PRX='plugin_probe|plugin:probe'
# shellcheck disable=SC2086
run "deniedMcpServers baseline (no deny)" "$PRX" $PBASE
# shellcheck disable=SC2086
run "deniedMcpServers bare key chrome-devtools" "$PRX" $PBASE --settings "$T/deny-bare.json"
# shellcheck disable=SC2086
run "deniedMcpServers plugin:probe:chrome-devtools" "$PRX" $PBASE --settings "$T/deny-qual.json"

# --- 3. settings.local.json deny of a user server (--mcp-config stand-in), then restore --
LOCAL="$FIX/.claude/settings.local.json"
echo '{"deniedMcpServers":[{"serverName":"chrome-devtools-signed-in"}]}' > "$LOCAL"
# shellcheck disable=SC2086
run "settings.local.json deny of user server chrome-devtools-signed-in" 'chrome-devtools' $BASE
rm -f "$LOCAL"
# shellcheck disable=SC2086
run "restore after removing the entry" 'chrome-devtools' $BASE

# --- 4. settings.local.json deny of a connector by display name, then restore -------------
# Not strict: connectors are the account's real ones. Names only, never called.
CRX='claude_ai_Google_Docs|claude\.ai Google Docs'
run "connector baseline (no deny)" "$CRX"
echo '{"deniedMcpServers":[{"serverName":"claude.ai Google Docs"}]}' > "$LOCAL"
run "settings.local.json deny of connector claude.ai Google Docs" "$CRX"
rm -f "$LOCAL"
run "connector restore after removing the entry" "$CRX"
