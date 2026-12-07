#!/usr/bin/env python3
"""Turn on auto-update for the laravel-claude-skills marketplace in the user settings file.

Sets `"autoUpdate": true` on the `laravel-claude-skills` entry of `extraKnownMarketplaces` in settings.json in
$CLAUDE_CONFIG_DIR (default ~/.claude), merging: every other key is kept, and the entry's `source` is kept (or
added as the GitHub repo when missing). The original bytes are saved to a new `settings.json.bak-<time>` beside
the file first (an earlier backup is never overwritten), and the new file is written to a temp file in the same
directory and renamed over the old one. A missing file is created with the entry, without a backup. A file that is
not valid JSON (an empty file included), or whose top level or `extraKnownMarketplaces` is not an object, is
refused and left untouched (exit 1, the message names the file). When the entry already has auto-update on and a
source, nothing is written.

`laravel-project-setup` runs this only after the user's yes, for a plugin install.

    python3 scripts/marketplace_autoupdate.py
    python3 scripts/marketplace_autoupdate.py --asked PROJECT
    python3 scripts/marketplace_autoupdate.py --record-asked PROJECT

The setup asks the question once per project. `--record-asked` writes `"auto_update_asked": true` under `laravel`
in PROJECT/.ai/skills-profile.json after the answer, a yes or a no (a new profile `{"version": 1, "laravel":
{...}}`, or merged with every other key kept, in the file's own indentation; through scripts/learnings.py's profile
writer, which refuses invalid JSON, a `laravel` that is not an object and a symlinked profile, exit 1). `--asked`
prints `asked` when that key is true, else `not asked` (an unreadable profile included). Neither touches the user
settings.

Proved by tests/gate/test_ll2_autoupdate.py and evals/selftests/test_auto_update_asked.py. Ported from craftcms-claude-skills
(scripts/marketplace_autoupdate.py). Standard library only.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from settings_io import SettingsError, read_settings, write_settings  # noqa: E402

MARKETPLACE = "laravel-claude-skills"
SOURCE = {"source": "github", "repo": "michtio/laravel-claude-skills"}
ASKED_KEY = "auto_update_asked"


def run() -> int:
    conf = os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude"
    path = Path(conf) / "settings.json"
    try:
        loaded = read_settings(path)  # writes through a symlinked settings.json, never replaces the link
    except SettingsError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    path, settings = loaded.path, loaded.data
    markets = settings.get("extraKnownMarketplaces", {})
    entry = markets.get(MARKETPLACE, {}) if isinstance(markets, dict) else None
    if not isinstance(entry, dict):
        print(f"{path}: unexpected structure (expected objects); nothing written.", file=sys.stderr)
        return 1
    if entry.get("autoUpdate") is True and "source" in entry:
        print(f"Auto-update is already on for {MARKETPLACE} in {path}.")
        return 0

    entry.setdefault("source", SOURCE)
    entry["autoUpdate"] = True
    markets[MARKETPLACE] = entry
    settings["extraKnownMarketplaces"] = markets

    write_settings(loaded, settings)  # timestamped backup first, then an atomic write that refuses a concurrent change
    print(f"Auto-update turned on for {MARKETPLACE} in {path}.")
    return 0


def asked(project: Path) -> int:
    """Print whether the setup already asked about auto-update in this project."""
    from learnings import Refusal, read_profile

    try:
        data = read_profile(project)
    except Refusal:
        data = None
    laravel = data.get("laravel") if isinstance(data, dict) else None
    flag = laravel.get(ASKED_KEY) if isinstance(laravel, dict) else None
    print("asked" if flag is True else "not asked")
    return 0


def record_asked(project: Path) -> int:
    """Record in the project's profile that the setup asked about auto-update."""
    from learnings import PROFILE_REL, Refusal, write_profile_key

    try:
        write_profile_key(project, ASKED_KEY, True)
    except Refusal as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(f"Recorded laravel.{ASKED_KEY} in {PROFILE_REL}.")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    try:
        if not args:
            return run()
        if len(args) == 2 and args[0] in ("--asked", "--record-asked"):
            project = Path(args[1])
            return asked(project) if args[0] == "--asked" else record_asked(project)
        print("usage: marketplace_autoupdate.py [--asked PROJECT | --record-asked PROJECT]", file=sys.stderr)
        return 64
    except (OSError, RuntimeError) as exc:
        print(f"marketplace_autoupdate: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
