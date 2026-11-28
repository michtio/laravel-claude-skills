# Trusting commands, paths and repository identity in tooling

Gap: not covered by Boost

Boost's skills are written for the application. A package that ships tooling (a setup command, a runner that asks before it runs a repository's commands, a trust list keyed on a project) also decides what it trusts. Each decision below was first made wrong in a field test, and each wrong version looked like a working check.

## Pitfall 1: approving a command by the bytes of one file

- `php artisan <cmd>` boots the whole app (service providers, config, routes and every class the command touches), so approving, caching or hashing a command by the bytes of `artisan` covers almost nothing; the same holds for `python -m <module>`. Treat both as task runners that run repository code.
- Consent keyed on a command string keys every repo file the command touches and refuses what it cannot resolve: any word can be a repo file (`sudo bin/build`, `xargs bin/build`), and any program found on PATH can live in the repository. Refuse shell syntax, inline code (`php -r`, `bash -c`) and directory changes; key a map of every repo file a word names and every repo program PATH finds, compared whole, so a file that appears later asks again.

## Pitfall 2: reading repository identity from git

- Stripping a fixed list of git variables does not neutralize git's environment: `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_<n>` and `GIT_CONFIG_VALUE_<n>` override `remote.origin.url` with no file at all, so an env file the repository loads (direnv) can spoof the identity a trust key is built from. Drop every `GIT_*` variable and set `GIT_CONFIG_NOSYSTEM=1` before reading repo identity.

## Pitfall 3: path containment by string

- `realpath` does not fold case, so a string comparison (`commonpath`, `str_starts_with`) misses a differently cased spelling of the project on a case-insensitive volume, the macOS default. Containment checks compare file identity, not only real-path strings: walk the parents and compare each with the root by device and inode (`os.path.samefile` in Python, `stat()` device and inode in PHP).

## How to test it

- Repository identity: set `GIT_CONFIG_COUNT=1`, `GIT_CONFIG_KEY_0=remote.origin.url` and a spoofed `GIT_CONFIG_VALUE_0`, read the identity, and assert the real URL comes back. Revert the strip to a fixed list and the test goes red.
- Containment: pass a differently cased spelling of a path inside the project and assert it counts as inside. Replace the identity walk with a string prefix check and the test goes red.
- Consent: a command that names a repo file through `sudo` or `xargs` asks; changing that file asks again; a command with a pipe, `php -r` or a `cd` is refused.

## Check

Review only.
