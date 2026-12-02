#!/usr/bin/env python3
"""Read-only inventory of what Claude Code loads into a Laravel project's context.

Lists personal skills, project skills (Boost's copies included), enabled plugins with their
skills, agents and servers, user and project agents, MCP servers (user and local scope from the
right .claude.json, the project's .mcp.json, plugin servers) and the claude.ai connectors that
were ever connected, each with source, name, description and an estimated listing cost. Flags
doubles (a personal skill shadowing the project copy, a user or project agent shadowing a pack
agent) and a stale pack plugin (against the latest release, else the head of develop).

It writes no file, keeps no cache and never prints a secret: a server is described by its
transport and command name or host only, never arguments, headers, query strings or env values.
Standard library only.

    python3 -I scripts/skills_inventory.py --project <project root> [--offline]

JSON on stdout and nothing else (diagnostics go to stderr). Exit 0 whenever the inventory ran,
with unreadable files named under `unreadable` and a failed lookup reported as `skipped`.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from urllib.parse import quote, urlparse

# ==========================================================================
# Constants
# ==========================================================================

PACK_PLUGIN = "laravel-claude-skills"
PACK_ID = "laravel-claude-skills@laravel-claude-skills"
PACK_REPO = "michtio/laravel-claude-skills"
UPDATE_COMMAND = "claude plugin update " + PACK_ID

# The pack's own agent names: the script's only built-in knowledge (R1). A test keeps this list
# in step with agents/.
PACK_AGENTS = (
    "laravel-builder",
    "laravel-debugger",
    "laravel-gate-writer",
    "laravel-planner",
    "laravel-review-checker",
    "laravel-reviewer",
    "laravel-reviewer-deep",
)

TRANSPORTS = ("stdio", "http", "sse", "ws")
MIN_SHA = 12

LISTING_CAP = 1536  # characters of name plus description Claude Code lists per skill
STDIO_TOKENS = 1000  # plan AD3: the local-server estimate
SERVER_TOKENS = 1000
CONNECTOR_TOKENS = 350  # plan AD3: 7K divided by 20
PLUGIN_BASE_TOKENS = 20
LOOKUP_TIMEOUT = 20


# ==========================================================================
# Reading files
# ==========================================================================


class Inventory:
    """Collects the lists and the files it could not read."""

    def __init__(self, project: str, config: str, home: str, offline: bool) -> None:
        self.project = project
        self.config = config
        self.home = home
        self.offline = offline
        self.skills: list[dict] = []
        self.plugins: list[dict] = []
        self.agents: list[dict] = []
        self.mcp_servers: list[dict] = []
        self.connectors: list[dict] = []
        self.unreadable: list[dict] = []
        self.disabled_servers: set[str] = set()  # per-project disabledMcpServers of the chosen .claude.json
        self.rejected_json: set[str] = set()  # disabledMcpjsonServers, any settings scope
        self.approved_json: set[str] = set()  # enabledMcpjsonServers, any settings scope
        self.approve_all = False  # enableAllProjectMcpServers, any settings scope

    # ----------------------------------------------------------------------
    # Files
    # ----------------------------------------------------------------------

    def read_text(self, path: str) -> str | None:
        """Text of a file, or None when it is absent or unreadable (unreadable is recorded)."""
        try:
            with open(path, encoding="utf-8-sig", errors="replace") as handle:
                return handle.read()
        except FileNotFoundError:
            return None
        except OSError as error:
            self.note_unreadable(path, error.strerror or type(error).__name__)
            return None

    def read_json(self, path: str):
        """Parsed JSON of a file, or None when absent, unreadable or not valid JSON."""
        text = self.read_text(path)
        if text is None:
            return None
        try:
            return json.loads(text)
        except ValueError as error:
            reason = getattr(error, "msg", None) or "invalid JSON"
            position = getattr(error, "pos", None)
            self.note_unreadable(path, "invalid JSON: %s%s" % (reason, "" if position is None else " (char %d)" % position))
            return None

    def note_unreadable(self, path: str, reason: str) -> None:
        if not any(entry["path"] == path for entry in self.unreadable):
            self.unreadable.append({"path": path, "reason": reason or "unreadable"})

    # ----------------------------------------------------------------------
    # Items
    # ----------------------------------------------------------------------

    def add_skill(self, source: str, plugin: dict | None, skill_dir: str, file_path: str) -> None:
        meta = frontmatter(self.read_text(file_path) or "")
        name = meta.get("name") or os.path.basename(skill_dir.rstrip("/"))
        if plugin:
            name = plugin["name"] + ":" + name
        description = meta.get("description") or "(no description)"
        self.skills.append(item(source, name, description, listing_tokens(name, description), plugin))

    def add_agent(self, source: str, plugin: dict | None, file_path: str) -> None:
        meta = frontmatter(self.read_text(file_path) or "")
        name = meta.get("name") or os.path.splitext(os.path.basename(file_path))[0]
        if plugin:
            name = plugin["name"] + ":" + name
        description = meta.get("description") or "(no description)"
        self.agents.append(item(source, name, description, listing_tokens(name, description), plugin))

    def add_server(self, source: str, name: str, config, plugin: dict | None = None) -> None:
        if not isinstance(config, dict):
            return
        if plugin:
            name = "plugin:%s:%s" % (plugin["name"], name)
        entry = item(source, name, describe_server(config), SERVER_TOKENS, plugin)
        entry["state"] = self.server_state(source, name)
        self.mcp_servers.append(entry)

    def server_state(self, source: str, name: str) -> str:
        """enabled, disabled or unapproved. est_tokens stays the cost when loaded; state says whether it loads."""
        if name in self.disabled_servers:
            return "disabled"
        if source != "project":
            return "enabled"
        if name in self.rejected_json:
            return "disabled"
        return "enabled" if self.approve_all or name in self.approved_json else "unapproved"


def item(source: str, name: str, description: str, tokens: int, plugin: dict | None) -> dict:
    return {
        "source": source,
        "name": name,
        "description": description,
        "est_tokens": max(1, tokens),
        "plugin_id": plugin["id"] if plugin else None,
    }


def listing_tokens(name: str, description: str) -> int:
    """Plan AD3: name plus description characters, capped at the listing cap, divided by four."""
    return min(len(name) + len(description), LISTING_CAP) // 4


# ==========================================================================
# Frontmatter and server descriptions
# ==========================================================================

KEY_LINE = re.compile(r"^([A-Za-z0-9_-]+):[ \t]*(.*)$")


def frontmatter(text: str) -> dict:
    """The top-level `key: value` pairs of a YAML frontmatter block, folded scalars joined."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    block: list[str] = []
    for line in lines[1:]:
        if line.strip() == "---":
            break
        block.append(line)
    else:
        return {}

    meta: dict = {}
    index = 0
    while index < len(block):
        match = KEY_LINE.match(block[index])
        index += 1
        if not match:
            continue
        key, value = match.group(1), match.group(2).strip()
        extra: list[str] = []
        while index < len(block) and (not block[index].strip() or block[index][0] in " \t"):
            if block[index].strip():
                extra.append(block[index].strip())
            index += 1
        if value in (">", "|", ">-", "|-", ">+", "|+", ""):
            value = " ".join(extra)
        elif extra:
            value = " ".join([value] + extra)
        meta[key] = unquote(value)
    return meta


def unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        inner = value[1:-1]
        return inner.replace('\\"', '"') if value[0] == '"' else inner.replace("''", "'")
    return value


def describe_server(config: dict) -> str:
    """`<type>: <command name>` or `<type>: <host>`: never arguments, headers, a path or a query."""
    url = config.get("url")
    kind = config.get("type")
    if not isinstance(kind, str) or kind not in TRANSPORTS:
        kind = "http" if isinstance(url, str) and url else "stdio"
    if isinstance(url, str) and url:
        host = None
        try:
            host = urlparse(url).hostname
        except ValueError:
            pass
        return "%s: %s" % (kind, host or "unknown host")
    command = config.get("command")
    if isinstance(command, str):
        for token in command.split():
            if "=" not in token:  # a leading NAME=value is an environment assignment, never printed
                return "%s: %s" % (kind, os.path.basename(token))
    return "%s: (command)" % kind


# ==========================================================================
# Scanning
# ==========================================================================


def same_path(left: str, right: str) -> bool:
    return os.path.realpath(left) == os.path.realpath(right)


def list_skill_dirs(root: str) -> list[tuple[str, str]]:
    """(directory, SKILL.md) pairs of the skill directories directly under a root; links followed."""
    found = []
    try:
        entries = sorted(os.listdir(root))
    except OSError:
        return found
    for entry in entries:
        directory = os.path.join(root, entry)
        file_path = os.path.join(directory, "SKILL.md")
        if os.path.isdir(directory) and os.path.isfile(file_path):
            found.append((directory, file_path))
    return found


def list_agent_files(root: str) -> list[str]:
    try:
        entries = sorted(os.listdir(root))
    except OSError:
        return []
    return [os.path.join(root, entry) for entry in entries if entry.endswith(".md") and os.path.isfile(os.path.join(root, entry))]


def inside(root: str, candidate: str) -> bool:
    root, candidate = os.path.realpath(root), os.path.realpath(candidate)
    return candidate == root or candidate.startswith(root + os.sep)


def manifest_paths(manifest, key: str, install: str) -> list[str]:
    """Extra component paths a plugin manifest names (a string or a list), kept inside the plugin."""
    value = manifest.get(key) if isinstance(manifest, dict) else None
    values = [value] if isinstance(value, str) else value if isinstance(value, list) else []
    paths = []
    for entry in values:
        if isinstance(entry, str):
            path = os.path.normpath(os.path.join(install, entry))
            if inside(install, path):
                paths.append(path)
    return paths


def scan_scoped(inv: Inventory) -> None:
    """Personal and project skills, user and project agents."""
    for directory, file_path in list_skill_dirs(os.path.join(inv.config, "skills")):
        inv.add_skill("personal", None, directory, file_path)
    for directory, file_path in list_skill_dirs(os.path.join(inv.project, ".claude", "skills")):
        inv.add_skill("project", None, directory, file_path)
    for file_path in list_agent_files(os.path.join(inv.config, "agents")):
        inv.add_agent("user", None, file_path)
    for file_path in list_agent_files(os.path.join(inv.project, ".claude", "agents")):
        inv.add_agent("project", None, file_path)


def enabled_scopes(inv: Inventory) -> dict[str, str]:
    """plugin id -> winning scope, for plugins whose winning setting is true (local over project over user)."""
    files = [
        ("user", os.path.join(inv.config, "settings.json")),
        ("project", os.path.join(inv.project, ".claude", "settings.json")),
        ("local", os.path.join(inv.project, ".claude", "settings.local.json")),
    ]
    winning: dict[str, tuple[str, bool]] = {}
    for scope, path in files:
        data = inv.read_json(path)
        plugins = data.get("enabledPlugins") if isinstance(data, dict) else None
        if isinstance(plugins, dict):
            for plugin_id, value in plugins.items():
                if isinstance(value, bool):
                    winning[plugin_id] = (scope, value)
    return {plugin_id: scope for plugin_id, (scope, value) in winning.items() if value}


def pick_record(inv: Inventory, records, scope: str):
    """The install record for this project: user scope, or a project/local record for this project."""
    if not isinstance(records, list):
        return None
    candidates = []
    for record in records:
        if not isinstance(record, dict) or not isinstance(record.get("installPath"), str):
            continue
        record_scope = record.get("scope")
        if record_scope in ("project", "local"):
            project_path = record.get("projectPath")
            if not isinstance(project_path, str) or not same_path(project_path, inv.project):
                continue
        candidates.append(record)
    for record in candidates:
        if record.get("scope") == scope:
            return record
    return candidates[0] if candidates else None


def scan_plugins(inv: Inventory) -> None:
    enabled = enabled_scopes(inv)
    installed = inv.read_json(os.path.join(inv.config, "plugins", "installed_plugins.json"))
    plugins = installed.get("plugins") if isinstance(installed, dict) else None
    if not isinstance(plugins, dict):
        return
    for plugin_id in sorted(enabled):
        record = pick_record(inv, plugins.get(plugin_id), enabled[plugin_id])
        if record is None:
            continue
        install = record["installPath"]
        manifest_path = os.path.join(install, ".claude-plugin", "plugin.json")
        manifest = inv.read_json(manifest_path)
        meta = manifest if isinstance(manifest, dict) else {}
        name = meta.get("name") if isinstance(meta.get("name"), str) and meta.get("name") else plugin_id.split("@")[0]
        description = meta.get("description") if isinstance(meta.get("description"), str) and meta.get("description") else "Plugin %s (no description)" % name
        version = str(record.get("version") or meta.get("version") or "unknown")
        plugin = {"id": plugin_id, "name": name}
        inv.plugins.append(dict(
            item(enabled[plugin_id], name, description, PLUGIN_BASE_TOKENS + listing_tokens(name, description), plugin),
            version=version,
            sha=record.get("gitCommitSha") if isinstance(record.get("gitCommitSha"), str) else "",
        ))
        scan_plugin_parts(inv, plugin, install, meta)


def scan_plugin_parts(inv: Inventory, plugin: dict, install: str, meta: dict) -> None:
    seen: set[str] = set()
    skill_roots = [os.path.join(install, "skills")] + manifest_paths(meta, "skills", install)
    for root in skill_roots:
        pairs = list_skill_dirs(root)
        if os.path.isfile(os.path.join(root, "SKILL.md")):
            pairs = [(root, os.path.join(root, "SKILL.md"))]
        for directory, file_path in pairs:
            real = os.path.realpath(file_path)
            if real not in seen:
                seen.add(real)
                inv.add_skill("plugin", plugin, directory, file_path)

    agent_files = list_agent_files(os.path.join(install, "agents"))
    for path in manifest_paths(meta, "agents", install):
        agent_files += [path] if os.path.isfile(path) else list_agent_files(path)
    for file_path in agent_files:
        real = os.path.realpath(file_path)
        if real not in seen:
            seen.add(real)
            inv.add_agent("plugin", plugin, file_path)

    sources = [inv.read_json(os.path.join(install, ".mcp.json"))]
    inline = meta.get("mcpServers")
    if isinstance(inline, dict):
        sources.append({"mcpServers": inline})
    for path in manifest_paths(meta, "mcpServers", install):
        sources.append(inv.read_json(path))
    for data in sources:
        for name, config in server_map(data).items():
            inv.add_server("plugin", name, config, plugin)


def server_map(data) -> dict:
    """The server table of a .mcp.json: under `mcpServers`, or a bare table of server objects."""
    if not isinstance(data, dict):
        return {}
    if isinstance(data.get("mcpServers"), dict):
        return data["mcpServers"]
    return data if data and all(isinstance(value, dict) for value in data.values()) else {}


def claude_json_path(config: str, home: str) -> str:
    """<home>/.claude.json for the default config dir, else <config dir>/.claude.json (home one never read)."""
    if same_path(config, os.path.join(home, ".claude")):
        return os.path.join(home, ".claude.json")
    return os.path.join(config, ".claude.json")


def string_list(value) -> set[str]:
    return {entry for entry in value if isinstance(entry, str)} if isinstance(value, list) else set()


def load_approvals(inv: Inventory) -> None:
    """The .mcp.json approval keys from the settings files, and the project's disabledMcpServers from .claude.json."""
    for path in (
        os.path.join(inv.config, "settings.json"),
        os.path.join(inv.project, ".claude", "settings.json"),
        os.path.join(inv.project, ".claude", "settings.local.json"),
    ):
        data = inv.read_json(path)
        if isinstance(data, dict):
            inv.rejected_json |= string_list(data.get("disabledMcpjsonServers"))
            inv.approved_json |= string_list(data.get("enabledMcpjsonServers"))
            if data.get("enableAllProjectMcpServers") is True:
                inv.approve_all = True
    data = inv.read_json(claude_json_path(inv.config, inv.home))
    projects = data.get("projects") if isinstance(data, dict) else None
    for key, entry in (projects.items() if isinstance(projects, dict) else []):
        if isinstance(entry, dict) and same_path(key, inv.project):
            inv.disabled_servers |= string_list(entry.get("disabledMcpServers"))


def scan_servers(inv: Inventory) -> None:
    data = inv.read_json(claude_json_path(inv.config, inv.home))
    if isinstance(data, dict):
        user = data.get("mcpServers")
        for name, config in (user.items() if isinstance(user, dict) else []):
            inv.add_server("user", name, config)
        projects = data.get("projects")
        for key, entry in (projects.items() if isinstance(projects, dict) else []):
            if isinstance(entry, dict) and same_path(key, inv.project) and isinstance(entry.get("mcpServers"), dict):
                for name, config in entry["mcpServers"].items():
                    inv.add_server("local", name, config)
        ever = data.get("claudeAiMcpEverConnected")
        for name in (ever if isinstance(ever, list) else []):
            if isinstance(name, str) and name:
                inv.connectors.append(item(
                    "claude.ai", name,
                    "claude.ai connector, ever connected on this account (token cost is an estimate)",
                    CONNECTOR_TOKENS, None,
                ))
    for name, config in server_map(inv.read_json(os.path.join(inv.project, ".mcp.json"))).items():
        inv.add_server("project", name, config)


# ==========================================================================
# Doubles
# ==========================================================================


def find_doubles(inv: Inventory) -> list[dict]:
    doubles = []
    personal = {entry["name"] for entry in inv.skills if entry["source"] == "personal"}
    project = {entry["name"] for entry in inv.skills if entry["source"] == "project"}
    for name in sorted(personal & project):
        doubles.append({
            "kind": "skill",
            "name": name,
            "sources": ["personal", "project"],
            "message": "skill %s: personal shadows the project copy" % name,
        })
    for source in ("user", "project"):
        for entry in sorted((e for e in inv.agents if e["source"] == source), key=lambda e: e["name"]):
            if entry["name"] in PACK_AGENTS:
                shadowed = "%s:%s" % (PACK_PLUGIN, entry["name"])
                doubles.append({
                    "kind": "agent",
                    "name": entry["name"],
                    "sources": [source],
                    "shadows": shadowed,
                    "message": "%s agent %s shadows the plugin agent %s" % (source, entry["name"], shadowed),
                })
    doubles.sort(key=lambda d: (d["kind"] != "skill", d["name"], d["sources"]))
    return doubles


# ==========================================================================
# Stale pack plugin
# ==========================================================================

VERSION = re.compile(r"^v?(\d+(?:\.\d+)*)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?$")


def parse_version(text: str):
    match = VERSION.match(text.strip())
    if not match:
        return None
    return tuple(int(part) for part in match.group(1).split(".")), match.group(2)


def pre_key(pre: str | None):
    """Semver pre-release order: a release outranks its pre-releases; identifiers compare piecewise."""
    if pre is None:
        return (1,)
    return (0,) + tuple((0, int(part), "") if part.isdigit() else (1, 0, part) for part in pre.split("."))


def version_key(parsed):
    numbers, pre = parsed
    trimmed = list(numbers)
    while len(trimmed) > 1 and trimmed[-1] == 0:
        trimmed.pop()
    return tuple(trimmed), pre_key(pre)


def lookup(endpoint: str):
    """JSON of a GitHub API endpoint through `gh api`; plain HTTPS only when gh is absent.

    Raises RuntimeError when the lookup fails; a failing gh is never retried over HTTPS.
    """
    gh = shutil.which("gh")
    if gh:
        try:
            done = subprocess.run([gh, "api", endpoint], capture_output=True, text=True, timeout=LOOKUP_TIMEOUT, stdin=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError) as error:
            raise RuntimeError("gh could not run: %s" % type(error).__name__)
        if done.returncode != 0:
            raise RuntimeError("gh api failed")
        output = done.stdout
    else:
        request = urllib.request.Request("https://api.github.com/" + endpoint, headers={"Accept": "application/vnd.github+json", "User-Agent": "skills-inventory"})
        try:
            with urllib.request.urlopen(request, timeout=LOOKUP_TIMEOUT) as response:
                output = response.read().decode("utf-8", "replace")
        except (OSError, ValueError) as error:
            raise RuntimeError("no gh, and the HTTPS lookup failed: %s" % type(error).__name__)
    try:
        return json.loads(output)
    except ValueError:
        raise RuntimeError("the lookup answered something that is not JSON")


def skipped(plugin: dict, reason: str) -> dict:
    return {
        "plugin_id": PACK_ID,
        "kind": "skipped",
        "installed": plugin["version"],
        "latest": None,
        "command": UPDATE_COMMAND,
        "message": "stale check skipped: %s" % reason,
    }


def stale_check(inv: Inventory) -> list[dict]:
    plugin = next((p for p in inv.plugins if p["plugin_id"] == PACK_ID), None)
    if plugin is None:
        return []
    if inv.offline:
        return [skipped(plugin, "--offline given")]
    try:
        releases = lookup("repos/%s/releases" % PACK_REPO)
        if not isinstance(releases, list):
            raise RuntimeError("unexpected releases answer")
        tags = [r["tag_name"] for r in releases if isinstance(r, dict) and not r.get("draft") and isinstance(r.get("tag_name"), str)]
        if tags:
            if commit_versioned(plugin):
                return compare_tag_commit(plugin, tags[0])
            return compare_release(plugin, tags[0])
        head = lookup("repos/%s/commits/develop" % PACK_REPO)
        sha = head.get("sha") if isinstance(head, dict) else None
        if not isinstance(sha, str) or len(sha) < MIN_SHA:
            raise RuntimeError("unexpected develop answer")
        return compare_develop(plugin, sha)
    except RuntimeError as error:
        return [skipped(plugin, str(error))]


def compare_release(plugin: dict, tag: str) -> list[dict]:
    latest = parse_version(tag)
    installed = parse_version(plugin["version"])
    if latest is None:
        return [skipped(plugin, "the latest release tag %s is not a version" % tag)]
    if installed is None:
        return [skipped(plugin, "the installed version %s is a commit, not comparable with release %s" % (plugin["version"], tag))]
    if version_key(installed) >= version_key(latest):
        return []
    latest_text = tag[1:] if tag.startswith("v") else tag
    return [{
        "plugin_id": PACK_ID,
        "kind": "release",
        "installed": plugin["version"],
        "latest": latest_text,
        "command": UPDATE_COMMAND,
        "message": "installed %s is older than the latest release %s; run: %s" % (plugin["version"], latest_text, UPDATE_COMMAND),
    }]


def compare_tag_commit(plugin: dict, tag: str) -> list[dict]:
    """A release exists and the installed version is a commit: compare it with the tag's commit."""
    sha = installed_commit(plugin)
    if not sha:
        return [skipped(plugin, "no installed commit is recorded")]
    answer = lookup("repos/%s/commits/%s" % (PACK_REPO, quote(tag, safe="")))
    head = answer.get("sha") if isinstance(answer, dict) else None
    if not isinstance(head, str) or len(head) < MIN_SHA:
        raise RuntimeError("unexpected answer for the commit of release %s" % tag)
    if sha[:12] == head[:12]:
        return []
    latest = tag[1:] if tag.startswith("v") else tag
    return [{
        "plugin_id": PACK_ID,
        "kind": "release",
        "installed": sha[:12],
        "latest": latest,
        "command": UPDATE_COMMAND,
        "message": "installed commit %s is not the commit of the latest release %s (%s); run: %s" % (sha[:12], tag, head[:12], UPDATE_COMMAND),
    }]


def commit_versioned(plugin: dict) -> bool:
    """The recorded version is a commit (the manifest has none): the first 12 characters of the sha, or no version."""
    if plugin["sha"] and plugin["version"] == plugin["sha"][:12]:
        return True
    return parse_version(plugin["version"]) is None


def installed_commit(plugin: dict) -> str:
    return plugin["sha"] or (plugin["version"] if re.fullmatch(r"[0-9a-f]{12,40}", plugin["version"]) else "")


def compare_develop(plugin: dict, head: str) -> list[dict]:
    sha = installed_commit(plugin)
    if not sha:
        return [skipped(plugin, "no installed commit is recorded")]
    if sha[:12] == head[:12]:
        return []
    return [{
        "plugin_id": PACK_ID,
        "kind": "develop",
        "installed": sha[:12],
        "latest": head[:12],
        "command": UPDATE_COMMAND,
        "message": "installed commit %s is behind the head of develop (%s); run: %s" % (sha[:12], head[:12], UPDATE_COMMAND),
    }]


# ==========================================================================
# Main
# ==========================================================================


def build(project: str, offline: bool) -> dict:
    home = os.path.expanduser("~")
    config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(home, ".claude")
    inv = Inventory(project, config, home, offline)
    load_approvals(inv)  # before any server is added: each server carries its state
    scan_scoped(inv)
    scan_plugins(inv)
    scan_servers(inv)
    plugins = [{k: v for k, v in plugin.items() if k != "sha"} for plugin in inv.plugins]
    result = {
        "skills": inv.skills,
        "plugins": plugins,
        "agents": inv.agents,
        "mcp_servers": inv.mcp_servers,
        "connectors": inv.connectors,
        "doubles": find_doubles(inv),
        "stale": stale_check(inv),
        "unreadable": inv.unreadable,
    }
    return result


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Read-only inventory of skills, plugins, agents and MCP servers.")
    parser.add_argument("--project", default=os.getcwd(), help="project root (default: the current directory)")
    parser.add_argument("--offline", action="store_true", help="skip the stale-plugin lookup")
    args = parser.parse_args(argv)
    json.dump(build(os.path.abspath(args.project), args.offline), sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
