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

Proved by tests/gate/test_ll2_autoupdate.py. Ported from craftcms-claude-skills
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


def main() -> int:
    try:
        return run()
    except (OSError, RuntimeError) as exc:
        print(f"marketplace_autoupdate: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
