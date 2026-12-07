#!/usr/bin/env python3
"""Proposes and applies context hides and denials for one Laravel project.

Reads the output of scripts/skills_inventory.py and the user's settings, and writes only what the
person chose, only to the project's `.claude/settings.local.json` (through a symlink, to its
target), plus a record of what it wrote and, on an explicit pick, one `chrome-devtools` entry in
the project's `.mcp.json`. User, managed and shared project settings are never written, and a
value that re-enables anything is never written: a lift removes the key. Standard library only.

    python3 -I scripts/context_write.py --project <root> --propose --inventory <file>
    python3 -I scripts/context_write.py --project <root> --status  --inventory <file>
    python3 -I scripts/context_write.py --project <root> --choices <file> [--inventory <file>]

--propose and --status are read-only and print one JSON object. --choices takes a JSON object with
the optional keys `skills_off` (names), `plugins_off` (plugin ids), `deny_servers`
(`{name, source}`, source as in the inventory), `lift` (`{kind: skill|plugin|server, name}`) and
`browser_server` (the name of the browser server to copy as `chrome-devtools`). Nothing chosen
writes no file at all. A settings file that is not a JSON object is refused, naming the file.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import importlib.util
import json
import os
import re
import sys
import tempfile

# ==========================================================================
# Constants
# ==========================================================================

LOCAL = os.path.join(".claude", "settings.local.json")
RECORD = os.path.join(".claude", ".laravel-claude-skills-context.json")
MCP_JSON = ".mcp.json"

PACK_SKILLS = ("laravel-gated-build", "laravel-package-verdicts", "laravel-pitfalls", "laravel-project-setup")
PACK_PLUGIN = "laravel-claude-skills"
BOOST_SERVER = "laravel-boost"
BROWSER_SERVER = "chrome-devtools"
OFFICIAL_BROWSER_SERVER = "plugin:chrome-devtools-mcp:chrome-devtools"
SKILL_OFF_VALUES = ("off", "user-invocable-only", "name-only")
SOURCES = ("project", "user", "local", "plugin", "claude.ai")


MANAGED_DIRS = {
    "darwin": "/Library/Application Support/ClaudeCode",
    "linux": "/etc/claude-code",
    "win32": "C:\\Program Files\\ClaudeCode",
}


class Refused(Exception):
    """A file or choice the script will not act on; the message names it."""


# ==========================================================================
# The inventory script's own reading logic (config dir rule, server table)
# ==========================================================================


def load_inventory_module():
    sys.dont_write_bytecode = True
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "skills_inventory.py")
    spec = importlib.util.spec_from_file_location("skills_inventory", path)
    if spec is None or spec.loader is None:
        raise Refused("cannot load %s" % path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ==========================================================================
# Files
# ==========================================================================


def read_object(path: str):
    """(object, text, sha) of a JSON object file, read once as bytes; (None, None, None) when absent.

    The sha is of the bytes this call read, so a write can refuse when the file changed since.
    Newlines are kept as they are. Refused when the file is not a JSON object.
    """
    try:
        with open(path, "rb") as handle:
            raw = handle.read()
    except FileNotFoundError:
        return None, None, None
    except OSError as error:
        raise Refused("%s cannot be read: %s" % (path, error.strerror or type(error).__name__))
    try:
        text = raw.decode("utf-8")
        data = json.loads(text.lstrip("\ufeff"))
    except ValueError as error:
        raise Refused("%s is not valid JSON (%s); nothing was written. Fix or remove it and run again." % (path, error))
    if not isinstance(data, dict):
        raise Refused("%s is not a JSON object; nothing was written. Fix or remove it and run again." % path)
    return data, text, hashlib.sha256(raw).hexdigest()


def read_lenient(path: str) -> dict:
    """A JSON object file read-only, {} when absent, unreadable or not an object (user settings)."""
    try:
        with open(path, encoding="utf-8-sig") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def indent_of(text: str | None):
    """The indentation unit of a JSON text: a tab, n spaces, or two spaces when there is none to copy."""
    if text:
        match = re.search(r"^([ \t]+)\S", text, re.M)
        if match:
            return match.group(1) if match.group(1)[0] == "\t" else len(match.group(1))
    return 2


def encode(data: dict, original: str | None) -> str:
    """JSON in the original's indentation, trailing newline and BOM as it had them."""
    body = json.dumps(data, indent=indent_of(original), ensure_ascii=False)
    newline = "\r\n" if original and "\r\n" in original else "\n"
    if newline == "\r\n":
        body = body.replace("\n", newline)
    if original is None or original.endswith("\n"):
        body += newline
    return ("﻿" if original and original.startswith("﻿") else "") + body


def digest(path: str):
    try:
        with open(path, "rb") as handle:
            return hashlib.sha256(handle.read()).hexdigest()
    except FileNotFoundError:
        return None


def write_atomic(target: str, text: str, expected: str | None) -> None:
    """Temp file beside the target, then rename; refuses when the target changed since it was read."""
    directory = os.path.dirname(target)
    if not os.path.isdir(directory):
        raise Refused("%s: the directory %s does not exist" % (target, directory))
    mode = None
    try:
        mode = os.stat(target).st_mode & 0o7777
    except FileNotFoundError:
        pass
    handle, temp = tempfile.mkstemp(dir=directory, prefix="." + os.path.basename(target) + ".", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="") as out:
            out.write(text)
            out.flush()
            os.fsync(out.fileno())
        if mode is None:
            umask = os.umask(0)
            os.umask(umask)
            mode = 0o666 & ~umask
        os.chmod(temp, mode)
        if digest(target) != expected:
            raise Refused("%s changed while it was being written." % target)
        os.replace(temp, target)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise


def back_up(target: str, expected: str | None):
    """A timestamped copy beside the target, of the bytes that were read; refuses when they changed."""
    if not os.path.exists(target):
        return None
    with open(target, "rb") as source:
        raw = source.read()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise Refused("%s changed since it was read." % target)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = "%s.%s.bak" % (target, stamp)
    counter = 1
    while os.path.exists(path):
        counter += 1
        path = "%s.%s-%d.bak" % (target, stamp, counter)
    with open(path, "xb") as copy:
        copy.write(raw)
    try:
        os.chmod(path, os.stat(target).st_mode & 0o7777)
    except OSError:
        pass
    return path


# ==========================================================================
# Settings model
# ==========================================================================


def string_list(value) -> list:
    return [entry for entry in value if isinstance(entry, str)] if isinstance(value, list) else []


def denied_names(settings: dict) -> set:
    names = set()
    for entry in settings.get("deniedMcpServers") if isinstance(settings.get("deniedMcpServers"), list) else []:
        if isinstance(entry, dict) and isinstance(entry.get("serverName"), str):
            names.add(entry["serverName"])
    return names


def off_sets(settings: dict) -> dict:
    """What one settings object already turns off: skills, plugins, servers."""
    overrides = settings.get("skillOverrides") if isinstance(settings.get("skillOverrides"), dict) else {}
    plugins = settings.get("enabledPlugins") if isinstance(settings.get("enabledPlugins"), dict) else {}
    return {
        "skills": {name for name, value in overrides.items() if value in SKILL_OFF_VALUES},
        "plugins": {name for name, value in plugins.items() if value is False},
        "servers": denied_names(settings) | set(string_list(settings.get("disabledMcpjsonServers"))),
    }


def merge_off(*sets: dict) -> dict:
    return {key: set().union(*(one[key] for one in sets)) for key in ("skills", "plugins", "servers")}


class Context:
    def __init__(self, project: str, managed_dir: str | None = None) -> None:
        self.managed_dir = managed_dir or MANAGED_DIRS.get(sys.platform if sys.platform in MANAGED_DIRS else "linux")
        self.project = os.path.abspath(project)
        self.home = os.path.expanduser("~")
        self.config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(self.home, ".claude")
        self.inventory_module = None
        self.local_link = os.path.join(self.project, LOCAL)
        self.local_target = os.path.realpath(self.local_link)
        self.record_path = os.path.join(self.project, RECORD)
        self.record_text = None
        self.record_sha = None

    def user_settings(self) -> dict:
        return read_lenient(os.path.join(self.config, "settings.json"))

    def managed_settings(self) -> list:
        """managed-settings.json, then every visible *.json of managed-settings.d in name order, read-only.

        Files that are absent, hidden, not JSON or not an object are skipped. MDM profiles, the
        Windows registry and server-managed settings are not files and are not read. Paths:
        https://code.claude.com/docs/en/managed-settings.md
        """
        found = [read_lenient(os.path.join(self.managed_dir, "managed-settings.json"))]
        drop_ins = os.path.join(self.managed_dir, "managed-settings.d")
        try:
            names = sorted(name for name in os.listdir(drop_ins) if name.endswith(".json") and not name.startswith("."))
        except OSError:
            names = []
        return found + [read_lenient(os.path.join(drop_ins, name)) for name in names]

    def higher_off(self) -> dict:
        """What user and managed settings already turn off (R18)."""
        return merge_off(off_sets(self.user_settings()), *(off_sets(one) for one in self.managed_settings()))

    def inventory_script(self):
        if self.inventory_module is None:
            self.inventory_module = load_inventory_module()
        return self.inventory_module

    def local_settings(self) -> dict:
        data, _, _ = read_object(self.local_target)
        return data or {}


def read_inventory(path: str | None) -> dict:
    if path is None:
        raise Refused("--inventory <file> is required")
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError) as error:
        raise Refused("the inventory file %s cannot be read: %s" % (path, error))
    if not isinstance(data, dict):
        raise Refused("the inventory file %s is not a JSON object" % path)
    return data


def items(inventory: dict, key: str) -> list:
    value = inventory.get(key)
    return [entry for entry in value if isinstance(entry, dict) and isinstance(entry.get("name"), str)] if isinstance(value, list) else []


def is_pack_plugin(entry: dict) -> bool:
    plugin_id = entry.get("plugin_id") or ""
    return entry.get("name") == PACK_PLUGIN or plugin_id.split("@")[0] == PACK_PLUGIN


def is_browser(name: str) -> bool:
    return name.startswith(BROWSER_SERVER) or name == OFFICIAL_BROWSER_SERVER


# ==========================================================================
# The record
# ==========================================================================


def empty_record() -> dict:
    return {
        "version": 1,
        "baseline": {"skills": [], "plugins": [], "servers": []},
        "hidden": {"skills": [], "plugins": []},
        "denied": [],
    }


def read_record(ctx: Context):
    """The record, or None when there is none. A record that cannot be read is refused, never overwritten."""
    data, text, sha = read_object(ctx.record_path)
    ctx.record_text, ctx.record_sha = text, sha
    if data is None:
        return None
    record = empty_record()
    baseline = data.get("baseline")
    if isinstance(baseline, dict):
        for key in record["baseline"]:
            record["baseline"][key] = string_list(baseline.get(key))
    hidden = data.get("hidden")
    if isinstance(hidden, dict):
        for key in record["hidden"]:
            record["hidden"][key] = string_list(hidden.get(key))
    for entry in data.get("denied") if isinstance(data.get("denied"), list) else []:
        if isinstance(entry, dict) and isinstance(entry.get("name"), str) and entry.get("source") in SOURCES:
            record["denied"].append({"name": entry["name"], "source": entry["source"]})
    record["has_baseline"] = isinstance(baseline, dict)
    return record


def baseline_of(inventory: dict) -> dict:
    return {
        "skills": sorted({entry["name"] for entry in items(inventory, "skills") if entry.get("source") == "personal"}),
        "plugins": sorted({entry.get("plugin_id") or entry["name"] for entry in items(inventory, "plugins")}),
        "servers": sorted({entry["name"] for entry in items(inventory, "mcp_servers") + items(inventory, "connectors")}),
    }


# ==========================================================================
# Propose
# ==========================================================================


def propose(ctx: Context, inventory: dict) -> dict:
    higher = ctx.higher_off()
    here = off_sets(ctx.local_settings())
    off_skills = higher["skills"] | here["skills"]
    off_plugins = higher["plugins"] | here["plugins"]
    off_servers = higher["servers"] | here["servers"]

    skills = sorted({
        entry["name"] for entry in items(inventory, "skills")
        if entry.get("source") == "personal" and entry["name"] not in PACK_SKILLS and entry["name"] not in off_skills
    })
    plugins = sorted({
        entry.get("plugin_id") or entry["name"] for entry in items(inventory, "plugins")
        if not is_pack_plugin(entry) and (entry.get("plugin_id") or entry["name"]) not in off_plugins
    })

    servers = []
    for entry in items(inventory, "mcp_servers") + items(inventory, "connectors"):
        name = entry["name"]
        if name in off_servers:
            continue
        kept = name == BOOST_SERVER or is_browser(name)
        servers.append({
            "name": name,
            "source": entry.get("source"),
            "description": entry.get("description"),
            "est_tokens": entry.get("est_tokens"),
            "state": entry.get("state"),
            "kept": kept,
            "proposed": not kept,
        })

    enabled = sum(
        entry["est_tokens"] for entry in items(inventory, "mcp_servers")
        if entry.get("state") == "enabled" and isinstance(entry.get("est_tokens"), int)
    )
    present = {entry["name"] for entry in items(inventory, "mcp_servers")}
    pick_from = [
        {"name": entry["name"], "source": entry.get("source")}
        for entry in items(inventory, "mcp_servers") if entry["name"].startswith(BROWSER_SERVER) and entry["name"] != BROWSER_SERVER
    ]
    offer = BROWSER_SERVER not in present and OFFICIAL_BROWSER_SERVER not in present and bool(pick_from)

    skill_set, plugin_set = set(skills), set(plugins)
    return {
        "candidates": {"skills": skills, "plugins": plugins},
        "candidate_details": {
            "skills": [
                {"name": e["name"], "description": e.get("description"), "est_tokens": e.get("est_tokens")}
                for e in items(inventory, "skills") if e.get("source") == "personal" and e["name"] in skill_set
            ],
            "plugins": [
                {"id": e.get("plugin_id") or e["name"], "description": e.get("description"), "est_tokens": e.get("est_tokens")}
                for e in items(inventory, "plugins") if (e.get("plugin_id") or e["name"]) in plugin_set
            ],
        },
        "servers": servers,
        "enabled_est_tokens": enabled,
        "off_by_higher": {
            "skills": sorted(higher["skills"]),
            "plugins": sorted(higher["plugins"]),
            "servers": sorted(higher["servers"]),
        },
        "browser": {"offer": offer, "pick_from": pick_from if offer else []},
    }


# ==========================================================================
# Status
# ==========================================================================


def present_entries(ctx: Context, record: dict) -> tuple[list, list, list]:
    """The record's hidden skills, hidden plugins and denied servers that are still in the file as written."""
    settings = ctx.local_settings()
    overrides = settings.get("skillOverrides") if isinstance(settings.get("skillOverrides"), dict) else {}
    plugins = settings.get("enabledPlugins") if isinstance(settings.get("enabledPlugins"), dict) else {}
    disabled = set(string_list(settings.get("disabledMcpjsonServers")))
    denied = denied_names(settings)
    skills = [name for name in record["hidden"]["skills"] if overrides.get(name) == "off"]
    hidden_plugins = [name for name in record["hidden"]["plugins"] if plugins.get(name) is False]
    servers = [
        entry for entry in record["denied"]
        if (entry["name"] in disabled if entry["source"] == "project" else entry["name"] in denied)
    ]
    return skills, hidden_plugins, servers


def status(ctx: Context, inventory: dict) -> dict:
    record = read_record(ctx)
    added = {"skills": [], "plugins": [], "servers": []}
    skills, plugins, servers = [], [], []
    if record is not None:
        if record["has_baseline"]:
            now = baseline_of(inventory)
            for key in added:
                added[key] = [name for name in now[key] if name not in set(record["baseline"][key])]
        skills, plugins, servers = present_entries(ctx, record)
    return {"added": added, "hidden": {"skills": sorted(skills), "plugins": sorted(plugins)}, "denied": servers}


# ==========================================================================
# Apply
# ==========================================================================


def choice_list(choices: dict, key: str) -> list:
    value = choices.get(key, [])
    if not isinstance(value, list):
        raise Refused("the choices key %s must be a list" % key)
    return value


def parse_choices(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as handle:
            choices = json.load(handle)
    except (OSError, ValueError) as error:
        raise Refused("the choices file %s cannot be read: %s" % (path, error))
    if not isinstance(choices, dict):
        raise Refused("the choices file %s is not a JSON object" % path)
    out = {"skills_off": [], "plugins_off": [], "deny_servers": [], "lift": [], "browser_server": None}
    for key in ("skills_off", "plugins_off"):
        for name in choice_list(choices, key):
            if not isinstance(name, str) or not name:
                raise Refused("%s holds a value that is not a name" % key)
            out[key].append(name)
    for entry in choice_list(choices, "deny_servers"):
        if not isinstance(entry, dict) or not isinstance(entry.get("name"), str) or entry.get("source") not in SOURCES:
            raise Refused("deny_servers entries need a name and a source (%s)" % ", ".join(SOURCES))
        out["deny_servers"].append({"name": entry["name"], "source": entry["source"]})
    for entry in choice_list(choices, "lift"):
        if not isinstance(entry, dict) or entry.get("kind") not in ("skill", "plugin", "server") or not isinstance(entry.get("name"), str):
            raise Refused("lift entries need a kind (skill, plugin or server) and a name")
        out["lift"].append({"kind": entry["kind"], "name": entry["name"]})
    pick = choices.get("browser_server")
    if pick is not None:
        if not isinstance(pick, str) or not pick:
            raise Refused("browser_server must be a server name")
        out["browser_server"] = pick
    return out


def container(settings: dict, key: str, kind) -> object:
    value = settings.get(key)
    if value is None:
        return kind()
    if not isinstance(value, kind):
        raise Refused("%s has a %s value that is not %s; nothing was written." % (LOCAL, key, "an object" if kind is dict else "a list"))
    return value


def merge(ctx: Context, settings: dict, record: dict, choices: dict, notes: list) -> dict:
    """Applies the choices to the settings object in place; returns what changed in the record."""
    higher = ctx.higher_off()
    wrote = {"skills": [], "plugins": [], "servers": []}

    def skip(what: str, why: str) -> None:
        notes.append("skipped %s: %s" % (what, why))

    for name in choices["skills_off"]:
        overrides = container(settings, "skillOverrides", dict)
        if name in PACK_SKILLS:
            skip(name, "the pack's own skills are never hidden")
        elif name in higher["skills"]:
            skip(name, "off by your user or team settings")
        elif name in overrides:
            skip(name, "this project's settings already set it")
        else:
            overrides[name] = "off"
            settings["skillOverrides"] = overrides
            wrote["skills"].append(name)

    for plugin_id in choices["plugins_off"]:
        enabled = container(settings, "enabledPlugins", dict)
        if plugin_id.split("@")[0] == PACK_PLUGIN:
            skip(plugin_id, "the pack's own plugin is never hidden")
        elif plugin_id in higher["plugins"]:
            skip(plugin_id, "off by your user or team settings")
        elif plugin_id in enabled:
            skip(plugin_id, "this project's settings already set it")
        else:
            enabled[plugin_id] = False
            settings["enabledPlugins"] = enabled
            wrote["plugins"].append(plugin_id)

    for entry in choices["deny_servers"]:
        name, source = entry["name"], entry["source"]
        if name in higher["servers"]:
            skip(name, "off by your user or team settings")
            continue
        if source == "project":
            listed = container(settings, "disabledMcpjsonServers", list)
            if name in listed:
                skip(name, "this project's settings already disable it")
                continue
            listed.append(name)
            settings["disabledMcpjsonServers"] = listed
        else:
            if source == "plugin" and not name.startswith("plugin:"):
                skip(name, "a plugin server is denied only by its plugin-qualified name plugin:<plugin>:<server>")
                continue
            listed = container(settings, "deniedMcpServers", list)
            if name in denied_names(settings):
                skip(name, "this project's settings already deny it")
                continue
            listed.append({"serverName": name})
            settings["deniedMcpServers"] = listed
        wrote["servers"].append({"name": name, "source": source})

    lifted = apply_lifts(settings, record, choices["lift"], notes)
    for name in wrote["skills"]:
        record["hidden"]["skills"].append(name)
    for name in wrote["plugins"]:
        record["hidden"]["plugins"].append(name)
    for entry in wrote["servers"]:
        record["denied"].append(entry)
    return {"wrote": wrote, "lifted": lifted}


def drop_empty(settings: dict, key: str) -> None:
    if key in settings and settings[key] in ({}, []):
        del settings[key]


def apply_lifts(settings: dict, record: dict, lifts: list, notes: list) -> list:
    """Removes only entries the record says this script wrote and that still read as it wrote them."""
    lifted = []
    for lift in lifts:
        kind, name = lift["kind"], lift["name"]
        if kind == "skill":
            overrides = settings.get("skillOverrides")
            if name in record["hidden"]["skills"] and isinstance(overrides, dict) and overrides.get(name) == "off":
                del overrides[name]
                record["hidden"]["skills"].remove(name)
                drop_empty(settings, "skillOverrides")
                lifted.append(lift)
                continue
        elif kind == "plugin":
            plugins = settings.get("enabledPlugins")
            if name in record["hidden"]["plugins"] and isinstance(plugins, dict) and plugins.get(name) is False:
                del plugins[name]
                record["hidden"]["plugins"].remove(name)
                drop_empty(settings, "enabledPlugins")
                lifted.append(lift)
                continue
        else:
            found = next((entry for entry in record["denied"] if entry["name"] == name), None)
            if found is not None:
                if found["source"] == "project":
                    listed = settings.get("disabledMcpjsonServers")
                    if isinstance(listed, list) and name in listed:
                        listed[:] = [value for value in listed if value != name]
                        record["denied"].remove(found)
                        drop_empty(settings, "disabledMcpjsonServers")
                        lifted.append(lift)
                        continue
                else:
                    listed = settings.get("deniedMcpServers")
                    if isinstance(listed, list) and name in denied_names(settings):
                        listed[:] = [v for v in listed if not (isinstance(v, dict) and v.get("serverName") == name)]
                        record["denied"].remove(found)
                        drop_empty(settings, "deniedMcpServers")
                        lifted.append(lift)
                        continue
        notes.append("not lifted: %s %s is not an entry this script wrote" % (kind, name))
    return lifted


def browser_entry(ctx: Context, name: str) -> dict:
    """command and args of a user, local or project server definition; never env or headers."""
    module = ctx.inventory_script()
    definition = None
    data, _, _ = read_object_quiet(module.claude_json_path(ctx.config, ctx.home))
    if isinstance(data, dict):
        user = data.get("mcpServers")
        if isinstance(user, dict) and isinstance(user.get(name), dict):
            definition = user[name]
        projects = data.get("projects")
        for key, entry in (projects.items() if isinstance(projects, dict) else []):
            if definition is None and isinstance(entry, dict) and module.same_path(key, ctx.project):
                servers = entry.get("mcpServers")
                if isinstance(servers, dict) and isinstance(servers.get(name), dict):
                    definition = servers[name]
    if definition is None:
        mcp, _, _ = read_object_quiet(os.path.join(ctx.project, MCP_JSON))
        table = mcp.get("mcpServers") if isinstance(mcp, dict) else None
        if isinstance(table, dict) and isinstance(table.get(name), dict):
            definition = table[name]
    if definition is None:
        raise Refused("the browser server %s is not a user, local or project server, so there is nothing to copy" % name)
    command = definition.get("command")
    if not isinstance(command, str) or not command:
        raise Refused("the browser server %s has no command (it is a URL server); nothing was written" % name)
    entry = {"command": command}
    if isinstance(definition.get("args"), list):
        entry["args"] = definition["args"]
    return entry


def read_object_quiet(path: str):
    try:
        return read_object(path)
    except Refused:
        return None, None, None


def same_file(left: str, right: str) -> bool:
    """Whether two paths name one file, also when one does not exist yet.

    Existing files: samefile (links, hard links, a case-insensitive filesystem). A file that does
    not exist yet: the same folder (samefile) and the same case-folded name, so a link to
    `Settings.json` is taken for `settings.json` where the filesystem ignores case. Conservative
    on a case-sensitive one: it may refuse a name that differs only in case.
    """
    if os.path.realpath(left) == os.path.realpath(right):
        return True
    try:
        if os.path.exists(left) and os.path.exists(right):
            return os.path.samefile(left, right)
        left_dir, right_dir = os.path.dirname(os.path.realpath(left)), os.path.dirname(os.path.realpath(right))
        same_dir = left_dir == right_dir or (os.path.isdir(left_dir) and os.path.isdir(right_dir) and os.path.samefile(left_dir, right_dir))
    except OSError:
        return False
    return same_dir and os.path.basename(left).casefold() == os.path.basename(right).casefold()


def under_folder(target: str, folder: str) -> bool:
    """Whether a target lies in a folder or below it, whatever the case of the names on the way.

    Walks the target's parents comparing each with samefile, and also compares the case-folded
    paths, which catches a parent that does not exist yet.
    """
    target, folder = os.path.realpath(target), os.path.realpath(folder)
    if target.casefold() == folder.casefold() or target.casefold().startswith(folder.casefold().rstrip(os.sep) + os.sep):
        return True
    parent = os.path.dirname(target)
    while parent and parent != os.path.dirname(parent):
        try:
            if os.path.isdir(parent) and os.path.isdir(folder) and os.path.samefile(parent, folder):
                return True
        except OSError:
            pass
        parent = os.path.dirname(parent)
    return False


def forbidden_targets(ctx: Context) -> list:
    """(key, path, reason): files no write may land in, through a link or not. The key names the
    script's own file (LOCAL, MCP_JSON, RECORD), which its own write may of course land in."""
    module = ctx.inventory_script()
    return [
        (None, os.path.join(ctx.config, "settings.json"), "your user settings"),
        (None, module.claude_json_path(ctx.config, ctx.home), "your .claude.json"),
        (None, os.path.join(ctx.home, ".claude.json"), "your .claude.json"),
        (None, os.path.join(ctx.config, ".claude.json"), "your .claude.json"),
        (None, os.path.join(ctx.project, ".claude", "settings.json"), "the project's shared settings"),
        (MCP_JSON, os.path.join(ctx.project, MCP_JSON), "the project's .mcp.json"),
        (LOCAL, ctx.local_target, "the project's settings.local.json"),
        (RECORD, os.path.realpath(ctx.record_path), "the record file"),
    ]


def check_target(ctx: Context, name: str, link: str, target: str) -> None:
    """Refuses a write target that resolves to a folder, the managed folder, or a file this script
    must never write: user settings, .claude.json, shared settings, or another file of its own."""
    if os.path.isdir(target):
        raise Refused("%s (%s) resolves to a folder, %s; nothing was written." % (name, link, target))
    if under_folder(target, ctx.managed_dir):
        raise Refused("%s (%s) resolves to %s, which is in the managed settings folder; nothing was written." % (name, link, target))
    for key, path, why in forbidden_targets(ctx):
        if key != name and same_file(target, path):
            raise Refused("%s (%s) resolves to %s, which is %s; nothing was written." % (name, link, target, why))


def roll_back(done: list, reason: str) -> str:
    """Undoes the writes already made, newest first; returns the message that says exactly what happened."""
    if not done:
        return "%s Nothing was written. Run again." % reason
    restored, failed = [], []
    for name, path, original, text, backup in reversed(done):
        try:
            if original is None:
                os.unlink(path)
            else:
                write_atomic(path, original, hashlib.sha256(text.encode("utf-8")).hexdigest())
            if backup is not None and os.path.exists(backup):
                os.unlink(backup)
            restored.append(name)
        except (Refused, OSError) as error:
            failed.append("%s (%s)" % (name, error))
    message = "%s Rolled back: %s." % (reason, ", ".join(restored) or "nothing")
    if failed:
        message += " Could not roll back: %s; the backup beside it holds the original." % ", ".join(failed)
    return message + " Run again."


def apply(ctx: Context, choices: dict, inventory: dict | None) -> dict:
    effective = any(choices[key] for key in ("skills_off", "plugins_off", "deny_servers", "lift")) or choices["browser_server"]
    if not effective:
        return {"written": [], "notes": []}

    notes: list = []
    written: list = []
    record = read_record(ctx)
    had_record = record is not None
    record = record or empty_record()
    record.pop("has_baseline", None)

    # Everything is read and validated before the first write; each file is read once, as bytes.
    try:
        settings, original, settings_sha = read_object(ctx.local_target)
    except Refused as error:
        raise Refused("settings.local.json: %s" % error)
    settings = settings if settings is not None else {}
    before = json.dumps(settings, sort_keys=True)
    outcome = merge(ctx, settings, record, choices, notes)
    settings_changed = json.dumps(settings, sort_keys=True) != before

    mcp_text = mcp_data = mcp_target = mcp_sha = None
    mcp_changed = False
    browser = None
    if choices["browser_server"]:
        pick = choices["browser_server"]
        offered = propose(ctx, inventory)["browser"] if inventory is not None else {"offer": False, "pick_from": []}
        if inventory is None:
            raise Refused("browser_server needs --inventory, to check the pick against the servers offered")
        if not offered["offer"] or pick not in [entry["name"] for entry in offered["pick_from"]]:
            raise Refused("%s is not a browser server on offer (a chrome-devtools server may already exist, or the name is not one of: %s); nothing was written." % (
                pick, ", ".join(entry["name"] for entry in offered["pick_from"]) or "none"))
        mcp_target = os.path.realpath(os.path.join(ctx.project, MCP_JSON))
        mcp_data, mcp_text, mcp_sha = read_object(mcp_target)
        mcp_data = mcp_data if mcp_data is not None else {}
        servers = container(mcp_data, "mcpServers", dict)
        browser = browser_entry(ctx, pick)
        servers[BROWSER_SERVER] = browser
        mcp_data["mcpServers"] = servers
        mcp_changed = True

    if not settings_changed and not mcp_changed:
        return {"written": [], "notes": notes}

    old_record = json.dumps(record, sort_keys=True)
    if inventory is not None:
        record["baseline"] = baseline_of(inventory)
    record_changed = had_record is False or json.dumps(record, sort_keys=True) != old_record or settings_changed

    # Targets are checked, and the bytes read are verified again, before anything is written.
    if settings_changed:
        check_target(ctx, LOCAL, ctx.local_link, ctx.local_target)
    if mcp_changed:
        check_target(ctx, MCP_JSON, os.path.join(ctx.project, MCP_JSON), mcp_target)
    record_target = os.path.realpath(ctx.record_path)
    if record_changed:
        check_target(ctx, RECORD, ctx.record_path, record_target)
    for path, sha, wanted in ((ctx.local_target, settings_sha, settings_changed), (mcp_target, mcp_sha, mcp_changed), (record_target, ctx.record_sha, record_changed)):
        if wanted and digest(path) != sha:
            raise Refused("%s changed since it was read. Nothing was written. Run again." % path)

    # Each write is undone if a later one fails: restore from the bytes read, or remove what the run created.
    done: list = []  # (name, path, original text or None, written text, backup path or None)
    try:
        if settings_changed:
            backup = back_up(ctx.local_target, settings_sha)
            text = encode(settings, original)
            write_atomic(ctx.local_target, text, settings_sha)
            done.append((LOCAL, ctx.local_target, original, text, backup))
        if mcp_changed:
            text = encode(mcp_data, mcp_text)
            write_atomic(mcp_target, text, mcp_sha)
            done.append((MCP_JSON, mcp_target, mcp_text, text, None))
        if record_changed:
            os.makedirs(os.path.dirname(record_target), exist_ok=True)
            text = encode(record, ctx.record_text)
            write_atomic(record_target, text, ctx.record_sha)
            done.append((RECORD, record_target, ctx.record_text, text, None))
    except (Refused, OSError) as error:
        raise Refused(roll_back(done, str(error)))
    written.extend(name for name, *_ in done)
    result = {"written": written, "notes": notes, "wrote": outcome["wrote"], "lifted": outcome["lifted"]}
    if browser is not None:
        result["browser_entry"] = {"name": BROWSER_SERVER, **browser}
    return result


# ==========================================================================
# Main
# ==========================================================================


def main(argv: list) -> int:
    parser = argparse.ArgumentParser(description="Propose and apply context hides and denials for one project.")
    parser.add_argument("--project", default=os.getcwd(), help="project root (default: the current directory)")
    parser.add_argument("--inventory", help="saved output of scripts/skills_inventory.py")
    parser.add_argument("--choices", help="the person's choices, a JSON object")
    parser.add_argument("--managed-dir", help="the managed settings folder to read (default: the system folder of this platform)")
    parser.add_argument("--propose", action="store_true", help="print the proposal; writes nothing")
    parser.add_argument("--status", action="store_true", help="print what was added, hidden and denied; writes nothing")
    args = parser.parse_args(argv)
    modes = [bool(args.propose), bool(args.status), args.choices is not None]
    if sum(modes) != 1:
        parser.error("give exactly one of --propose, --status and --choices")

    ctx = Context(args.project, args.managed_dir)
    try:
        if args.propose:
            result = propose(ctx, read_inventory(args.inventory))
        elif args.status:
            result = status(ctx, read_inventory(args.inventory))
        else:
            choices = parse_choices(args.choices)
            inventory = read_inventory(args.inventory) if args.inventory else None
            result = apply(ctx, choices, inventory)
    except Refused as error:
        sys.stderr.write("%s\n" % error)
        return 1
    json.dump(result, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
