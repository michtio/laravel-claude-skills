# Contributing

## Before a pull request

Run `sh scripts/check.sh` and the gate tests (`python3 -m unittest discover -s tests/gate`). Both must pass. A change to behavior a user sees also updates the README, the docs and the changelog.

## Changelog

`CHANGELOG.md` lists what changes for someone whose Claude sessions run the pack. Eval cases, tests, `scripts/check.sh` gates, CI and release tooling get no entry.

Each entry is one `- ` line: one sentence that starts with a past-tense verb (`Added`, `Fixed a bug where ...`) or with its subject ("`laravel-builder` now ..."; a first release describes what it ships in the present tense), ending in a period, at most 200 characters, then an optional pull request or issue link after one space. No bold lead-in, no em or en dash, no second line. Skill, agent, script and setting names go in backticks.

Entries sit under domain subheaders, only those needed. The domains are `Skills`, `Agents`, `Setup`, `Installation and updates` and the ones listed here:

<!-- changelog-domains -->
- Outside builders
<!-- /changelog-domains -->

A patch release may use a flat list instead. There is no `### Added`, `### Changed` or `### Fixed` section: the verb is the first word of the entry.

Every released section opens with a `### Highlights` block of one to four bullets, each `- New: `, `- Improved: ` or `- Fixed: ` and a plain sentence of at most 100 characters ending in a period: no backticks, file names, paths or links. The update notice shows these lines.

`python3 scripts/highlights_check.py --entries CHANGELOG.md` checks all of this; `scripts/check.sh` runs it.

## Release process

1. Rename `## [Unreleased]` to `## <version>` and write its Highlights block last, from the final entries.
2. Run `bash scripts/release.sh <version>`. It refuses a version that is not semver, a missing `python3`, a section without a valid Highlights block, or a failing `scripts/check.sh`, and then changes nothing. It then reads the unbuilt Should requirements, from `--shoulds FILE` (one `R<n> | <title> | <issue url>` per line) or from the specs' Shoulds marked `(not built in <version>: #<n>)`, and refuses an unreadable file (exit 66), a malformed line or a `#<n>` link without a GitHub origin (exit 65). On success it stamps the heading as `## <version> - YYYY-MM-DD` and adds each Should whose issue is not listed yet to `ROADMAP.md` under `## Unbuilt Shoulds`. `--dry-run` prints what it would move and changes no file. It never commits, tags or pushes.
3. Review the diff and commit on a release branch, merge it into the release line (`v1` for 1.x), tag `v<version>` there and push the tag, then back-merge into `develop`. The release workflow publishes the GitHub release from the changelog section, ending with the sponsorship line; the highest stable version tag is marked Latest and a prerelease never is.
