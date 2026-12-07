#!/usr/bin/env python3
"""The project's local queue of pack learnings (R2 to R5 of the learning-loop spec).

The orchestrating session queues each non-empty `Learnings:` line of a verified
hand-back here and, at the end of a build or review, follows
resources/boost/skills/laravel-gated-build/references/pack-learnings.md to ask
before anything is reported. The script reads nothing outside the project and
this pack, and touches the network only through `gh` in `post --yes`.

    python3 scripts/learnings.py [--project DIR] add "<text>" [--agent NAME]
    python3 scripts/learnings.py [--project DIR] list
    python3 scripts/learnings.py [--project DIR] render [ID ...]
    python3 scripts/learnings.py [--project DIR] clear [ID ...]
    python3 scripts/learnings.py [--project DIR] post [--yes --confirm DIGEST] [--comment ID=NUMBER ...]
                                                     [--fill 'ID:HEADING=TEXT' ...] [ID ...]
    python3 scripts/learnings.py [--project DIR] setting [report|off]

add      Reads the text (from stdin when it is `-`), scrubs it (absolute, home and Windows paths, domains, URLs outside
         a short list of public documentation hosts, email addresses and
         token-like strings), splits it on " ; " and appends one JSON line per
         learning to <project>/.ai/pack-learnings.jsonl. Queues nothing for
         `none`, blank text, when `laravel.pack_learnings` is `off`, or when
         the profile cannot be read. A new queue is listed in .gitignore.
list     One line per queued entry (id, time, agent, text), then a count.
render   Each entry (or only the given ids) as an issue, with the field labels
         of .github/ISSUE_TEMPLATE/learning.yml as headings, in its order.
post     Without --yes: prints the full text of every issue and comment it
         would post and the digest of that text, posts nothing and exits 2.
         While a `<fill in: ...>` placeholder remains it says so; --fill sets
         a field (Pack version, Laravel version, Boost version, What was
         expected, Evidence) for an entry, or for every entry with `*` as the
         ID; the text is scrubbed like a queued learning.
         --yes needs --confirm DIGEST: it posts only when DIGEST is the digest
         of the text it would post now, else it refuses and posts nothing.
         Then, after `gh auth status`: one issue per entry, or a comment on
         the issue NUMBER that --comment names for it, in
         michtio/laravel-claude-skills; each posted entry leaves the queue.
         Without an authenticated gh it posts nothing and prints a prefilled
         issue link instead.
clear    Removes the given ids, every entry when none are given.
setting  Prints `laravel.pack_learnings` from .ai/skills-profile.json, or
         writes `report` or `off` there, keeping every other key.

Exit codes: 0 done; 1 refused (setting off, unknown id, bad value or profile,
failed post); 2 a preview (post without --yes). Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, urlsplit

PACK = Path(__file__).resolve().parent.parent
PACK_REPO = "michtio/laravel-claude-skills"
PACK_PACKAGE = "michtio/laravel-claude-skills"
QUEUE_REL = Path(".ai") / "pack-learnings.jsonl"
PROFILE_REL = Path(".ai") / "skills-profile.json"
SETTINGS = ("report", "off")
HEADINGS = ["Pack version", "Laravel version", "Boost version", "Skill or agent", "What happened",
            "What was expected", "Evidence", "Scrub note"]
# The fields a `<fill in: ...>` placeholder can stand in, which `post --fill` sets.
FILLABLE = ("Pack version", "Laravel version", "Boost version", "What was expected", "Evidence")
PLACEHOLDER = "<fill in:"
NEW_ISSUE = f"https://github.com/{PACK_REPO}/issues/new?template=learning.yml"
MAX_TEXT = 1500
MAX_LINK = 2000

# Public documentation hosts a learning may cite as evidence. Any other host is removed.
DOC_HOSTS = ("laravel.com", "php.net", "packagist.org", "pestphp.com", "getcomposer.org",
             "ddev.readthedocs.io", "ddev.com", "docs.anthropic.com", "code.claude.com")
# github.com only for Laravel's public repositories and this pack.
GITHUB_OK = re.compile(r"^https?://github\.com/(laravel/|michtio/laravel-claude-skills(/|$))", re.I)

# Country and common generic TLDs. File extensions (php, md, sh, json) and Laravel config keys (app.debug)
# are left alone on purpose, so a host under an unlisted TLD survives: a documented false negative, caught by
# the session's re-read and the user's preview (references/pack-learnings.md).
TLDS = ("com|net|org|io|co|dev|app|uk|be|nl|de|fr|eu|us|ca|au|ch|at|es|it|se|no|dk|fi|pl|ie|lu|pt|cz|gr|hu|ro|"
        "jp|cn|in|br|mx|nz|za|ru|ua|tr|il|kr|sg|hk|tw|me|tv|cc|ai|gg|biz|info|name|pro|shop|store|site|website|"
        "space|blog|page|live|news|media|xyz|online|agency|studio|digital|cloud|tech|host|systems|solutions|"
        "test|local|localhost|example|invalid|internal|lan|corp|home|"
        r"ddev\.site|herd|valet")

SECRET_PATTERNS = [
    # header and key=value shapes first, so the name stays and only the value goes
    (re.compile(r"(?i)\b(authorization\s*:\s*)(?:bearer|basic|token)?\s*\S+"), r"\1<secret>"),
    (re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{6,}"), r"\1 <secret>"),
    (re.compile(r"(?i)\b(cookie\s*:\s*)[^\n]+?(?=\s*$|\s+(?:was|is|and|in|on|from)\b)"), r"\1<secret>"),
    (re.compile(r"(?i)\b((?:[a-z_]*_)?(?:password|passwd|secret(?:[_-]?key)?|token|api[_-]?key|private[_-]?key|"
                r"access[_-]?key|app_key)['\"]?\s*[:=]\s*)['\"]?[^\s'\",;}]+['\"]?"), r"\1<secret>"),
    (re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"), "<secret>"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "<secret>"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{16,}"), "<secret>"),
    # provider prefixes: Stripe-style (sk_, pk_, rk_, with live or test), webhook secrets, GitLab, npm, Shopify,
    # Google, SendGrid, Hugging Face, DigitalOcean
    (re.compile(r"\b(?:sk|pk|rk)_(?:live_|test_)?[A-Za-z0-9]{12,}"), "<secret>"),
    (re.compile(r"\bwhsec_[A-Za-z0-9+/=]{12,}"), "<secret>"),
    (re.compile(r"\bglpat-[A-Za-z0-9_-]{16,}"), "<secret>"),
    (re.compile(r"\bnpm_[A-Za-z0-9]{20,}"), "<secret>"),
    (re.compile(r"\bshp(?:at|ss|ca|pa)_[A-Za-z0-9]{16,}"), "<secret>"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{30,}"), "<secret>"),
    (re.compile(r"\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}"), "<secret>"),
    (re.compile(r"\bhf_[A-Za-z0-9]{20,}"), "<secret>"),
    (re.compile(r"\bdop_v1_[a-f0-9]{32,}"), "<secret>"),
    (re.compile(r"\bxox[abprse]-[A-Za-z0-9-]{10,}"), "<secret>"),
    (re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), "<secret>"),
    (re.compile(r"\bbase64:[A-Za-z0-9+/]{20,}={0,2}"), "<secret>"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"), "<secret>"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(-----END [A-Z ]*PRIVATE KEY-----|$)", re.S), "<secret>"),
    (re.compile(r"\b[0-9a-fA-F]{32,}\b"), "<secret>"),
    # long mixed strings of letters and digits (base64 keys, signed tokens)
    (re.compile(r"\b(?=[A-Za-z0-9+/_-]*[0-9])(?=[A-Za-z0-9+/_-]*[A-Z])(?=[A-Za-z0-9+/_-]*[a-z])"
                r"[A-Za-z0-9+/_-]{32,}={0,2}"), "<secret>"),
    # a short key-like prefix (`key-`, `live_`, `tok_`) before a run of 20+ letters and digits with a digit in it
    (re.compile(r"\b[A-Za-z]{2,10}[_-](?=[A-Za-z0-9]*[0-9])[A-Za-z0-9]{20,}\b"), "<secret>"),
    # any other run of 32+ letters, digits, `_` and `-` with at least 4 digits (a lowercase key, a UUID); pack
    # file and test names have fewer digits, so they stay
    (re.compile(r"(?<![\w-])(?=(?:[A-Za-z_-]*[0-9]){4})[A-Za-z0-9_-]{32,}(?![\w-])"), "<secret>"),
]

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
# Any scheme (http, file, mysql, redis, ...): a DSN goes whole, its user, password and host with it.
URL = re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s<>'\"`)\]]*", re.I)
SCP_REMOTE = re.compile(r"\b[\w.-]+@[\w.-]+:[^\s'\"`<>]+")
IPV4 = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?(?![\w.])")
DOMAIN = re.compile(r"(?<![\w@./-])(?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)+(?:" + TLDS + r")(?!\.?[\w-])", re.I)
# A Windows drive path, with backslashes or forward slashes (C:\\Users\\x, C:/Users/x).
WIN_PATH = re.compile(r"(?<![\w])[A-Za-z]:[\\/](?:Users[\\/][A-Za-z0-9._-]+(?: [A-Za-z0-9._-]+){0,3}[\\/])?"
                      r"[^\s'\"`<>|]*")
# A UNC path (\\\\server\\share\\file) or its forward-slash form (//server/share/file): the host goes with it.
UNC_PATH = re.compile(r"(?<![\w\\/:])(?:\\\\[A-Za-z0-9._$-]+\\|//[A-Za-z0-9._$-]+/)[^\s'\"`<>|]*")
# IPv6: eight groups, or a compressed form with `::` (link-local fe80::1%eth0, ::1, ::ffff:10.0.0.1).
# A match must hold a digit, so `Bad::add` (a PHP static call on hex-like names) stays.
_H = r"[0-9A-Fa-f]{1,4}"
IPV6 = re.compile(r"(?<![\w:.])(?:(?:" + _H + r":){7}" + _H + r"|(?:" + _H + r":){1,7}:(?:" + _H + r"(?::" + _H +
                  r"){0,6})?|::" + _H + r"(?::" + _H + r"){0,6})(?:(?<=:)\d{1,3}(?:\.\d{1,3}){3}|\.\d{1,3}(?:\.\d{1,3}){2})?"
                  r"(?:%[\w.]+)?(?![\w:])")
# A home directory whose user name holds spaces: the name and the path after it go together.
HOME_SPACED = re.compile(r"(?<![\w.:/<>-])/(?:Users|home)/[A-Za-z0-9._-]+(?: [A-Za-z0-9._-]+){1,3}/[^\s'\"`<>|,;)]*")
HOME_PATH = re.compile(r"(?<![\w/])~/[^\s'\"`<>|,;)]*")
# A host without a scheme, with its path: judged and kept or removed as a whole, like a URL.
BARE_URL = re.compile(r"(?<![\w@./:-])(?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)+(?:" + TLDS +
                      r")(?![\w-])(?:[:/][^\s<>'\"`)\]]*)?", re.I)
ABS_PATH = re.compile(r"(?<![\w.:/<>-])/[A-Za-z0-9._@~+-]+(?:/[^\s'\"`<>|,;)]*)+")


class Refusal(Exception):
    """A refusal: printed on stderr, exit 1."""


# ----------------------------------------------------------------------------
# scrubbing
# ----------------------------------------------------------------------------

def pack_skills() -> set:
    root = PACK / "resources" / "boost" / "skills"
    return {p.name for p in root.iterdir() if p.is_dir()} if root.is_dir() else set()


def _path_tail(path: str) -> str:
    """The part of an absolute path that is the pack's own, else `<path>`.

    A path inside this pack (a checkout, vendor/michtio/laravel-claude-skills/ or a
    skill Boost installed under .claude/skills/) keeps its pack-relative tail, and a
    path inside vendor/laravel/ keeps that tail. Anything else is the user's.
    """
    norm = path.replace("\\", "/")
    for marker in ("/vendor/michtio/laravel-claude-skills/", "/laravel-claude-skills/"):
        i = norm.find(marker)
        if i != -1:
            tail = norm[i + len(marker):]
            if tail and not re.search(r"(?i)(users|home)/", tail):
                return tail
    m = re.search(r"/\.claude/skills/([^/]+)/(.*)$", norm)
    if m and m.group(1) in pack_skills():
        return f"resources/boost/skills/{m.group(1)}/{m.group(2)}"
    i = norm.find("/vendor/laravel/")
    if i != -1:
        return norm[i + 1:]
    return "<path>"


def scrub(text: str) -> tuple:
    """Return the scrubbed text and the kinds of thing removed."""
    removed: list = []

    def note(kind: str) -> None:
        if kind not in removed:
            removed.append(kind)

    kept: list = []

    def keep_url(m: re.Match) -> str:
        url = m.group(0).rstrip(".,;:")
        rest = m.group(0)[len(url):]
        full = url if re.match(r"^[a-z][a-z0-9+.-]*://", url, re.I) else "https://" + url
        try:
            parts = urlsplit(full)
            host = (parts.hostname or "").lower()
        except ValueError:
            parts, host = None, ""
        public = parts is not None and parts.scheme.lower() in ("http", "https") and not parts.username \
            and not parts.password
        if public and (GITHUB_OK.match(full) and host == "github.com"
                       or any(host == h or host.endswith("." + h) for h in DOC_HOSTS)):
            kept.append(url)
            return f"\x00{len(kept) - 1}\x00" + rest
        note("URLs")
        return "<url>" + rest

    out = text
    for pat, repl in SECRET_PATTERNS[:3]:
        if pat.search(out):
            note("token-like strings")
            out = pat.sub(repl, out)
    out = URL.sub(keep_url, out)
    out = BARE_URL.sub(lambda m: keep_url(m) if "/" in m.group(0) else m.group(0), out)
    if SCP_REMOTE.search(out):
        note("URLs")
        out = SCP_REMOTE.sub("<url>", out)
    if EMAIL.search(out):
        note("email addresses")
        out = EMAIL.sub("<email>", out)
    for pat in (HOME_SPACED, UNC_PATH, WIN_PATH, HOME_PATH, ABS_PATH):
        if pat.search(out):
            note("absolute paths")
            out = pat.sub(lambda m: _path_tail(m.group(0)), out)

    def ipv6(m: re.Match) -> str:
        if not re.search(r"\d", m.group(0)):
            return m.group(0)
        note("IP addresses")
        return "<ip>"

    out = IPV6.sub(ipv6, out)
    if IPV4.search(out):
        note("IP addresses")
        out = IPV4.sub("<ip>", out)
    if DOMAIN.search(out):
        note("domains")
        out = DOMAIN.sub("<domain>", out)
    for pat, repl in SECRET_PATTERNS[3:]:
        if pat.search(out):
            note("token-like strings")
            out = pat.sub(repl, out)
    out = re.sub(r"\x00(\d+)\x00", lambda m: kept[int(m.group(1))], out)
    out = re.sub(r"\s+", " ", out).strip()
    if len(out) > MAX_TEXT:
        out = out[:MAX_TEXT].rstrip() + " [cut]"
        note("text beyond a short excerpt")
    return out, removed


# ----------------------------------------------------------------------------
# profile setting
# ----------------------------------------------------------------------------

def read_profile(project: Path):
    """The decoded profile, or None when there is none. Refuses a file that is not a JSON object."""
    path = project / PROFILE_REL
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise Refusal(f"{PROFILE_REL} is not valid JSON ({error}); fix it by hand. Nothing was changed.")
    if not isinstance(data, dict):
        raise Refusal(f"{PROFILE_REL} does not hold a JSON object; fix it by hand. Nothing was changed.")
    return data


def setting(project: Path) -> str:
    """`report` or `off` from the profile; `` when it sets neither (collecting then follows the default yes);
    `invalid` when the profile cannot be read, which is never taken as a yes."""
    try:
        data = read_profile(project)
    except Refusal:
        return "invalid"
    laravel = data.get("laravel") if isinstance(data, dict) else None
    value = laravel.get("pack_learnings") if isinstance(laravel, dict) else None
    return value if value in SETTINGS else ""


def indentation(text: str) -> int:
    m = re.search(r"^( +)\S", text, re.M)
    return len(m.group(1)) if m else 4


def write_setting(project: Path, value: str) -> None:
    if value not in SETTINGS:
        raise Refusal(f"the value must be report or off, not {value!r}. Nothing was changed.")
    write_profile_key(project, "pack_learnings", value)


def write_profile_key(project: Path, key: str, value) -> None:
    """Set `laravel.<key>` in the project's profile, keeping every other key and the file's indentation."""
    path = project / PROFILE_REL
    guard(project, path)
    data = read_profile(project)
    text = path.read_text(encoding="utf-8-sig") if data is not None else ""
    if data is None:
        data = {"version": 1}
    laravel = data.get("laravel")
    if laravel is None or laravel == []:
        laravel = {}
    if not isinstance(laravel, dict):
        raise Refusal(f"{PROFILE_REL}: `laravel` is not a JSON object; fix it by hand. Nothing was changed.")
    laravel[key] = value
    data["laravel"] = laravel
    guard(project, path)
    atomic_write(path, json.dumps(data, indent=indentation(text), ensure_ascii=False) + "\n")


def guard(project: Path, path: Path) -> None:
    """Refuse a write through a symlink, or to a path that resolves outside the project."""
    rel = path.relative_to(project)
    probe = project
    for part in rel.parts:
        probe = probe / part
        if probe.is_symlink():
            raise Refusal(f"refusing to write through a symlink: {probe.relative_to(project)}. Nothing was changed.")
    root = project.resolve()
    if path.exists() and root not in path.resolve().parents:
        raise Refusal(f"refusing {rel}: it resolves outside the project. Nothing was changed.")


def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        if path.exists():
            os.chmod(tmp, path.stat().st_mode & 0o777)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


# ----------------------------------------------------------------------------
# queue
# ----------------------------------------------------------------------------

def read_queue(project: Path) -> list:
    q = project / QUEUE_REL
    if not q.is_file():
        return []
    entries = []
    for line in q.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(entry, dict):
                entries.append(entry)
    return entries


def write_queue(project: Path, entries: list) -> None:
    q = project / QUEUE_REL
    if not entries and not q.exists():
        return
    guard(project, q)
    atomic_write(q, "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entries))


def ignore_queue(project: Path) -> None:
    """List the queue in the project's .gitignore when no line does yet (setup does the same with --pack-learnings)."""
    path = project / ".gitignore"
    current = path.read_text(encoding="utf-8") if path.exists() else ""
    rel = QUEUE_REL.as_posix()
    if any(line.strip() in (rel, "/" + rel) for line in current.splitlines()):
        return
    guard(project, path)
    eol = "\r\n" if "\r\n" in current else "\n"
    prefix = current if not current or current.endswith("\n") else current + eol
    atomic_write(path, prefix + rel + eol)


def cmd_add(project: Path, text: str, agent) -> int:
    current = setting(project)
    if current == "off":
        print("pack_learnings is off in .ai/skills-profile.json; nothing queued")
        return 0
    if current == "invalid":
        print(f"{PROFILE_REL} cannot be read; nothing queued", file=sys.stderr)
        return 0
    if text == "-":
        text = sys.stdin.read()
    text = re.sub(r"^\s*Learnings:\s*", "", text or "", flags=re.I)
    parts = [p.strip() for p in re.split(r"\s+;\s+", text) if p.strip()]
    parts = [p for p in parts if p.lower().rstrip(".") != "none"]
    if not parts:
        print("nothing to queue")
        return 0
    entries = read_queue(project)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    agent_clean = re.sub(r"[^A-Za-z0-9_.:-]", "", agent or "")[:60] or None
    added = 0
    for part in parts:
        clean, removed = scrub(part)
        if not clean or any(e.get("text") == clean for e in entries):
            continue
        eid = hashlib.sha1(f"{now}|{len(entries)}|{clean}".encode()).hexdigest()[:8]
        entries.append({"id": eid, "time": now, "agent": agent_clean, "text": clean, "scrubbed": removed})
        added += 1
        print(f"queued {eid}: {clean}")
    if added:
        write_queue(project, entries)
        ignore_queue(project)
    return 0


def cmd_list(project: Path) -> int:
    entries = read_queue(project)
    for e in entries:
        print(f"{e.get('id', '?')}  {e.get('time', '?')}  {e.get('agent') or '-'}  {e.get('text', '')}")
    print(f"{len(entries)} learning(s) queued")
    return 0


def cmd_clear(project: Path, ids: list) -> int:
    entries = read_queue(project)
    keep = [e for e in entries if ids and e.get("id") not in ids]
    write_queue(project, keep)
    print(f"cleared {len(entries) - len(keep)} learning(s); {len(keep)} left")
    return 0


# ----------------------------------------------------------------------------
# the report
# ----------------------------------------------------------------------------

def locked_version(project: Path, package: str):
    """The version of a package in the project's composer.lock (packages or packages-dev), without a leading v."""
    try:
        data = json.loads((project / "composer.lock").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    for key in ("packages", "packages-dev"):
        for pkg in data.get(key) or []:
            if isinstance(pkg, dict) and pkg.get("name") == package:
                version = re.sub(r"^v(?=\d)", "", str(pkg.get("version", "")))
                return version or None
    return None


def pack_version(project: Path) -> str:
    version = locked_version(project, PACK_PACKAGE)
    if version:
        return version
    try:
        version = json.loads((PACK / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")).get("version")
    except (OSError, ValueError, AttributeError):
        version = None
    return version if isinstance(version, str) and version else "<fill in: the pack version>"


def versions(project: Path) -> dict:
    return {
        "Pack version": pack_version(project),
        "Laravel version": locked_version(project, "laravel/framework") or "<fill in: the project's Laravel version>",
        "Boost version": locked_version(project, "laravel/boost") or "<fill in: the project's Boost version>",
    }


def title_of(e: dict) -> str:
    text = e.get("text", "")
    return "[Learning] " + (text[:70].rstrip() + ("..." if len(text) > 70 else ""))


def pack_names() -> set:
    """The names the `Skill or agent` field may carry: the pack's skills and agents, and `other`."""
    agents = PACK / "agents"
    names = {p.stem for p in agents.glob("*.md")} if agents.is_dir() else set()
    return pack_skills() | names | {"other"}


def agent_of(e: dict) -> str:
    """The entry's skill or agent when it is one of the pack's (a plugin prefix dropped), else `other`.

    A queue line edited by hand can hold anything there; only a pack name reaches a posted body.
    """
    agent = str(e.get("agent") or "")
    agent = agent.split(":", 1)[1] if agent.startswith("laravel-claude-skills:") else agent
    return agent if agent in pack_names() else "other"


def body_of(e: dict, known: dict, fills: dict = None) -> str:
    """The issue body: one `### <heading>` section per field of learning.yml, in its order."""
    text = e.get("text", "")
    removed = e.get("scrubbed") or []
    note = ("Scrubbed before queuing: " + ", ".join(removed) + " removed." if removed
            else "Scrubbed before queuing: nothing matched the scrub rules.")
    note += " No secrets, absolute paths, hostnames or client names."
    urls = [u.rstrip(".,;") for u in re.findall(r"https?://\S+", text)]
    evidence = "\n".join(f"- {u}" for u in urls) or \
        "<fill in: a documentation URL, a source path at a version, a probe or a failing test>"
    fields = dict(known)
    fields.update({
        "Skill or agent": agent_of(e),
        "What happened": text,
        "What was expected": "<fill in: what the skill or agent should have done>",
        "Evidence": evidence,
        "Scrub note": note,
    })
    fields.update(fills or {})
    lines = []
    for heading in HEADINGS:
        lines += [f"### {heading}", "", fields[heading], ""]
    return "\n".join(lines).rstrip("\n") + "\n"


def render_one(e: dict, known: dict) -> str:
    return "\n".join([f"<!-- entry {e.get('id', '?')} -->", f"Title: {title_of(e)}", "", body_of(e, known)])


def cmd_render(project: Path, ids: list) -> int:
    entries = read_queue(project)
    if ids:
        entries = [e for e in entries if e.get("id") in ids]
    if not entries:
        print("no learnings queued")
        return 0
    known = versions(project)
    print("\n---\n\n".join(render_one(e, known) for e in entries), end="")
    return 0


# ----------------------------------------------------------------------------
# posting
# ----------------------------------------------------------------------------

def comment_body(e: dict, known: dict, fills: dict = None) -> str:
    return "Another report of this, from a session's learning:\n\n" + body_of(e, known, fills)


def parse_fills(items: list, queued: set) -> dict:
    """`ID:HEADING=TEXT` items as {id or `*`: {heading: scrubbed text}}, and the kinds the scrub removed."""
    fills: dict = {}
    removed: list = []
    for item in items:
        m = re.fullmatch(r"([^:=\s]+):([^=]+)=(.*)", item, re.S)
        if not m:
            raise Refusal(f"--fill takes 'ID:HEADING=TEXT', not {item!r}. Nothing was posted.")
        eid, heading, text = m.group(1), m.group(2).strip(), m.group(3)
        if eid != "*" and eid not in queued:
            raise Refusal(f"--fill names {eid}, which is not queued. Nothing was posted.")
        if heading not in FILLABLE:
            raise Refusal(f"--fill can set {', '.join(FILLABLE)}, not {heading!r}. Nothing was posted.")
        clean, kinds = scrub(text)
        if not clean or PLACEHOLDER in clean:
            raise Refusal(f"--fill for {eid} {heading} is empty after the scrub. Nothing was posted.")
        fills.setdefault(eid, {})[heading] = clean
        removed += [k for k in kinds if k not in removed]
    return fills, removed


def planned(selected: list, targets: dict, known: dict, fills: dict) -> list:
    """What `post` would send, in order: (id, kind, target, title, body)."""
    plan = []
    for e in selected:
        eid = e.get("id")
        own = {**fills.get("*", {}), **fills.get(eid, {})}
        if eid in targets:
            plan.append((eid, "comment", targets[eid], "", comment_body(e, known, own)))
        else:
            plan.append((eid, "issue", "", title_of(e), body_of(e, known, own)))
    return plan


def digest_of(plan: list) -> str:
    """The digest of the exact text to be posted: any change to an id, a target, a title or a body changes it."""
    return hashlib.sha256(json.dumps(plan, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def placeholders(plan: list) -> list:
    """`<id> <heading>` for each field still holding a `<fill in: ...>` placeholder."""
    found = []
    for eid, _kind, _target, _title, body in plan:
        for heading, value in re.findall(r"(?ms)^### (.+?)\n\n(.*?)(?=^### |\Z)", body):
            if PLACEHOLDER in value:
                found.append(f"{eid} {heading}")
    return found


def run_gh(args: list):
    try:
        return subprocess.run(["gh", *args], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None


def prefilled_link(e: dict) -> str:
    link = NEW_ISSUE + "&title=" + quote(title_of(e), safe="")
    longer = link + "&what-happened=" + quote(e.get("text", ""), safe="")
    return longer if len(longer) <= MAX_LINK else link


def cmd_post(project: Path, ids: list, comments: list, yes: bool, confirm=None, fill_items=None) -> int:
    current = setting(project)
    if current == "off":
        raise Refusal("pack_learnings is off in .ai/skills-profile.json: nothing is posted. "
                      "`learnings.py setting report` turns reporting back on.")
    if current == "invalid":
        raise Refusal(f"{PROFILE_REL} cannot be read, so it is not taken as a yes. Nothing was posted.")
    entries = read_queue(project)
    for e in entries:
        # A queue line edited by hand, or written by another tool, is scrubbed again before it is shown.
        clean, removed = scrub(str(e.get("text", "")))
        e["text"] = clean
        e["scrubbed"] = list(dict.fromkeys([*(e.get("scrubbed") or []), *removed]))
    queued = {e.get("id") for e in entries}
    targets = {}
    for item in comments:
        m = re.fullmatch(r"([^=\s]+)=#?(\d+)", item)
        if not m:
            raise Refusal(f"--comment takes ID=NUMBER, not {item!r}. Nothing was posted.")
        if m.group(1) not in queued:
            raise Refusal(f"--comment names {m.group(1)}, which is not queued. Nothing was posted.")
        targets[m.group(1)] = m.group(2)
    if confirm is not None and not yes:
        raise Refusal("--confirm goes with --yes. Nothing was posted.")
    fills, fill_removed = parse_fills(fill_items or [], queued)
    unknown = [i for i in ids if i not in queued]
    if unknown:
        raise Refusal("not queued: " + ", ".join(unknown) + ". Nothing was posted.")
    wanted = set(ids) | set(targets) if ids else queued
    selected = [e for e in entries if e.get("id") in wanted]
    if not selected:
        print("no learnings queued; nothing to post")
        return 0
    known = versions(project)
    if fill_removed:
        for e in selected:
            e["scrubbed"] = list(dict.fromkeys([*(e.get("scrubbed") or []), *fill_removed]))
    plan = planned(selected, targets, known, fills)
    missing = placeholders(plan)
    digest = digest_of(plan)

    if not yes:
        for eid, kind, target, title, body in plan:
            if kind == "comment":
                print(f"=== {eid}: comment on {PACK_REPO}#{target} ===")
                print(body)
            else:
                print(f"=== {eid}: new issue in {PACK_REPO} ===")
                print(f"Title: {title}")
                print()
                print(body)
        print(f"Nothing posted. {len(selected)} item(s) shown above.")
        if missing:
            print("Placeholders remain; fill each with --fill 'ID:HEADING=TEXT' and show the text again before "
                  "asking: " + ", ".join(missing))
        print(f"Digest: {digest}")
        print("Post them only after a yes in the user's own message to this text, with the same arguments and "
              f"--yes --confirm {digest}.")
        return 2

    if confirm is None:
        raise Refusal("--yes needs --confirm with the digest the preview printed for this exact text, which the "
                      "person said yes to. Nothing was posted.")
    if confirm != digest:
        raise Refusal(f"--confirm {confirm} is not the digest of the text that would be posted now ({digest}): "
                      "the queue, the ids, the comments or the fills changed since the preview. Show the text "
                      "again and ask. Nothing was posted.")

    auth = run_gh(["auth", "status"])
    if auth is None or auth.returncode != 0:
        print("gh is missing or not logged in: nothing was posted. File each report yourself:")
        for e in selected:
            eid = e.get("id")
            if eid in targets:
                print(f"- {eid}: comment on https://github.com/{PACK_REPO}/issues/{targets[eid]} with the text shown")
            else:
                print(f"- {eid}: {prefilled_link(e)}")
        print("Clear an entry with `learnings.py clear <id>` once its report is filed.")
        return 1

    failed = 0
    for eid, kind, target, title, body in plan:
        if kind == "comment":
            proc = run_gh(["issue", "comment", target, "--repo", PACK_REPO, "--body", body])
        else:
            proc = run_gh(["issue", "create", "--repo", PACK_REPO, "--title", title, "--body", body])
        if proc is None or proc.returncode != 0:
            failed += 1
            reason = (proc.stderr or proc.stdout).strip() if proc is not None else "gh could not run"
            print(f"{eid}: not posted ({reason}); it stays queued", file=sys.stderr)
            continue
        write_queue(project, [x for x in read_queue(project) if x.get("id") != eid])
        print(f"{eid}: posted {proc.stdout.strip()}")
    left = len(read_queue(project))
    print(f"posted {len(selected) - failed} of {len(selected)}; {left} learning(s) left in the queue")
    return 1 if failed else 0


def cmd_setting(project: Path, value) -> int:
    if value is None:
        current = setting(project)
        print(current or "unset")
        return 0
    write_setting(project, value)
    print(f"pack_learnings: {value}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default=".", help="project root (default: the current directory)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add", help="scrub and queue a learning")
    a.add_argument("text", nargs="?", default="", help="the learning, or - to read it from stdin")
    a.add_argument("--agent", help="the agent or skill the hand-back came from")
    sub.add_parser("list", help="print the queued learnings")
    r = sub.add_parser("render", help="print each entry in the learning.yml shape")
    r.add_argument("ids", nargs="*")
    c = sub.add_parser("clear", help="remove the given ids, or every entry")
    c.add_argument("ids", nargs="*")
    p = sub.add_parser("post", help="show, or with --yes post, the queued learnings")
    p.add_argument("--yes", action="store_true", help="post: the user said yes to the text shown")
    p.add_argument("--confirm", metavar="DIGEST", help="with --yes: the digest the preview printed for that text")
    p.add_argument("--fill", action="append", default=[], metavar="ID:HEADING=TEXT",
                   help="set a placeholder field for an entry, or for every entry with * (repeatable)")
    p.add_argument("--comment", action="append", default=[], metavar="ID=NUMBER",
                   help="comment on issue NUMBER instead of filing a new issue for ID (repeatable)")
    p.add_argument("ids", nargs="*")
    s = sub.add_parser("setting", help="print or write laravel.pack_learnings")
    s.add_argument("value", nargs="?")
    args = ap.parse_args(argv)
    project = Path(args.project).resolve()
    try:
        if args.cmd == "add":
            return cmd_add(project, args.text, args.agent)
        if args.cmd == "list":
            return cmd_list(project)
        if args.cmd == "render":
            return cmd_render(project, args.ids)
        if args.cmd == "post":
            return cmd_post(project, args.ids, args.comment, args.yes, args.confirm, args.fill)
        if args.cmd == "setting":
            return cmd_setting(project, args.value)
        return cmd_clear(project, args.ids)
    except Refusal as refusal:
        print(f"learnings.py: {refusal}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
