"""Shared helpers for the update notice, "just updated" and auto-update gate tests.

Contract: tests/gate/CONTRACT.md, section LL2. Standard library only, no network beyond 127.0.0.1: the
release lookup goes to a local stub (ReleaseStub) through LARAVEL_SKILLS_UPDATE_URL, the clock is a `date`
stub first on PATH, and every run gets an environment built from scratch (nothing inherited but PATH).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT_REL = Path("scripts/update-check.sh")
AUTOUPDATE = REPO / "scripts/marketplace_autoupdate.py"
HOOKS_JSON = REPO / "hooks/hooks.json"
PLUGIN_JSON = REPO / ".claude-plugin/plugin.json"
MARKETPLACE_JSON = REPO / ".claude-plugin/marketplace.json"

PACK = "laravel-claude-skills"
RELEASE_PAGE = "https://github.com/michtio/laravel-claude-skills/releases/tag/v"
UPDATE_COMMAND = "claude plugin update laravel-claude-skills@laravel-claude-skills"
SPONSOR_LINKS = ("https://github.com/sponsors/michtio", "https://buymeacoffee.com/michtio")
OPT_OUTS = ("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC", "DISABLE_UPDATES", "DISABLE_AUTOUPDATER")
HOOK_TIMEOUT = 5
DAY = 86400
HOUR = 3600
BASE_NOW = 1_800_000_000

HIGHLIGHT_NEW = "The notice shows what is new in a release."
HIGHLIGHT_FIXED = "A lookup that fails stays silent."
OUTSIDE_CANARY = "Canary entry outside the highlights block."

REAL_DATE = shutil.which("date") or "/bin/date"


def release_body(*bullets: str, canary: bool = True) -> str:
    """A release body as the pack's release workflow writes it: the changelog section of the tag."""
    parts = []
    if bullets:
        parts.append("### Highlights\n\n" + "\n".join(f"- {b}" for b in bullets) + "\n")
    if canary:
        parts.append(f"### Skills\n\n- {OUTSIDE_CANARY}\n")
    return "\n".join(parts)


DEFAULT_BODY = release_body(f"New: {HIGHLIGHT_NEW}", f"Fixed: {HIGHLIGHT_FIXED}")


def changelog(installed: str, bullets: tuple = (f"New: {HIGHLIGHT_NEW}",), with_block: bool = True) -> str:
    block = ""
    if with_block:
        block = "### Highlights\n\n" + "\n".join(f"- {b}" for b in bullets) + "\n\n"
    return (
        "# Changelog\n\n## [Unreleased]\n\n### Skills\n\n- Added a thing nobody released yet.\n\n"
        f"## {installed} - 2026-12-10\n\n{block}### Skills\n\n- {OUTSIDE_CANARY}\n\n"
        "## 0.9.0 - 2026-11-01\n\n### Highlights\n\n- New: Old release highlight.\n\n### Skills\n\n- Old entry.\n"
    )


class ReleaseStub:
    """A local stand-in for the GitHub releases API. Modes: ok, error, garbage, hang."""

    def __init__(self, tag: str = "v1.2.0", body: str = DEFAULT_BODY, mode: str = "ok"):
        self.tag, self.body, self.mode = tag, body, mode
        self.requests: list[dict] = []
        self._release = threading.Event()
        stub = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                stub.requests.append({"line": self.requestline, "path": self.path, "headers": dict(self.headers)})
                if stub.mode == "hang":
                    stub._release.wait(8)
                    return
                if stub.mode == "error":
                    self.send_response(500)
                    self.end_headers()
                    return
                payload = b"<html>not json</html>" if stub.mode == "garbage" else json.dumps(
                    {"tag_name": stub.tag, "body": stub.body}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/repos/michtio/laravel-claude-skills/releases/latest"
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self._thread.start()

    def count(self) -> int:
        return len(self.requests)

    def close(self) -> None:
        self._release.set()
        self.server.shutdown()
        self.server.server_close()


class Result:
    def __init__(self, proc: subprocess.CompletedProcess, elapsed: float):
        self.stdout, self.stderr, self.code, self.elapsed = proc.stdout, proc.stderr, proc.returncode, elapsed

    def message(self) -> dict:
        """The one JSON object on stdout."""
        if not self.stdout.strip():
            raise AssertionError(f"the hook printed nothing (exit {self.code}): {self.stderr.strip()[:200]}")
        return json.loads(self.stdout)

    def text(self) -> str:
        return self.message()["systemMessage"]

    def context(self):
        return self.message().get("hookSpecificOutput", {}).get("additionalContext")


class Plugin:
    """A temporary plugin root (the repo's scripts linked in), data folder, project and user settings."""

    def __init__(self, installed: str = "1.1.0", changelog_text: str | None = None):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.base = base
        self.root = base / "plugin"
        self.data = base / "data"
        self.project = base / "project"
        self.home = base / "home"
        self.bin = base / "bin"
        self.elsewhere = base / "elsewhere"
        for d in (self.root / ".claude-plugin", self.project, self.home, self.bin, self.elsewhere):
            d.mkdir(parents=True)
        (self.root / "scripts").symlink_to(REPO / "scripts")
        self.set_version(installed)
        (self.root / "CHANGELOG.md").write_text(changelog_text or changelog(installed), encoding="utf-8")
        clock = self.bin / "date"
        clock.write_text(f'#!/bin/sh\nif [ "$1" = "+%s" ]; then echo "$FAKE_NOW"; else exec {REAL_DATE} "$@"; fi\n')
        clock.chmod(0o755)

    def __enter__(self) -> "Plugin":
        return self

    def __exit__(self, *exc) -> None:
        self._tmp.cleanup()

    def cleanup(self) -> None:
        self._tmp.cleanup()

    def set_version(self, version: str) -> None:
        (self.root / ".claude-plugin/plugin.json").write_text(
            json.dumps({"name": PACK, "version": version}) + "\n", encoding="utf-8")

    def record(self, version: str) -> None:
        self.data.mkdir(parents=True, exist_ok=True)
        (self.data / "installed-version").write_text(version + "\n", encoding="utf-8")

    def recorded(self) -> str | None:
        path = self.data / "installed-version"
        if not path.is_file():
            return None
        lines = path.read_text(encoding="utf-8").splitlines()
        return lines[0] if lines else ""

    def installed_json(self, packages, composer: int = 2) -> None:
        path = self.project / "vendor/composer/installed.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"packages": packages} if composer == 2 else packages), encoding="utf-8")

    def tree(self) -> dict:
        """Every file and directory of the plugin root without following the scripts link, with its bytes."""
        found = {}
        for dirpath, dirnames, filenames in os.walk(self.root, followlinks=False):
            for name in dirnames + filenames:
                p = Path(dirpath) / name
                found[str(p.relative_to(self.root))] = None if p.is_dir() or p.is_symlink() else p.read_bytes()
        return found

    def env(self, url: str | None = None, now: int = BASE_NOW, **extra) -> dict:
        env = {
            "PATH": f"{self.bin}{os.pathsep}{os.environ.get('PATH', '/usr/bin:/bin')}",
            "HOME": str(self.home),
            "CLAUDE_PLUGIN_ROOT": str(self.root),
            "CLAUDE_PLUGIN_DATA": str(self.data),
            "FAKE_NOW": str(now),
            "LANG": "en_US.UTF-8",
        }
        if url is not None:
            env["LARAVEL_SKILLS_UPDATE_URL"] = url
        env.update(extra)
        return env

    def run(self, stub: ReleaseStub | None = None, shell: str = "sh", now: int = BASE_NOW, cwd=None,
            url: str | None = None, timeout: int = 20, **extra) -> Result:
        target = url if url is not None else (stub.url if stub else "http://127.0.0.1:9/none")
        env = self.env(target, now, **extra)
        start = time.monotonic()
        proc = subprocess.run([shell, str(self.root / SCRIPT_REL)], cwd=cwd or self.elsewhere, env=env,
                              capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=timeout)
        return Result(proc, time.monotonic() - start)


def strip_escapes(text: str) -> str:
    import re
    return re.sub(r"\x1b\[[0-9;]*m", "", text)
