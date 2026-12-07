# Privacy

This page says what the pack sends off your machine, to whom, and how to have it removed. The pack has no telemetry: it never sends usage data, analytics or anything about your projects on its own.

## What leaves your machine

### The update check

For a plugin install, at session start, at most once a day (once an hour after a failed check), the pack asks the GitHub API for its latest release (`api.github.com/repos/michtio/laravel-claude-skills/releases/latest`). The request carries no user or project data: only a fixed client name and the normal network details any request has, such as your IP address, which GitHub receives under the [GitHub General Privacy Statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement). It is off when `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`, `DISABLE_UPDATES` or `DISABLE_AUTOUPDATER` is set, and without a network nothing is sent.

The Composer half of the notice, and the pack version `claude-skills:setup` prints, come from a local read of your project's `vendor/composer/installed.json`, with no further request.

The context step of the `laravel-project-setup` skill (`scripts/skills_inventory.py`) checks whether your installed pack is behind with the same kind of lookup of the pack's public repository: its releases (`api.github.com/repos/michtio/laravel-claude-skills/releases`); when your install records a commit instead of a version, the commit of the latest release (`.../commits/<tag>`); and when the pack has no release yet, the latest commit on its main branch (`.../commits/develop`). `--offline` skips all three. When `gh` is installed it asks through `gh api`, signed in as your GitHub account, so GitHub sees which account asked; without `gh` it is a plain HTTPS request with no account.

### Learning reports, only on your yes

When the pack's agents hit a gap in its rules, they note a learning. At the end of a build or review, Claude shows you the full text of each learning report and asks whether to post it. Only after your explicit yes is it posted, as a public issue or comment on the pack's GitHub repository (`michtio/laravel-claude-skills`), under your own GitHub account (through `gh`, or a prefilled link you submit yourself). It is then public and GitHub's privacy statement applies. No answer, a no or a non-interactive session posts nothing. The preview prints a digest of the exact text; Claude passes that digest to the post only after your yes, and the pack's script then refuses, posting nothing, when the text no longer matches it or a field is still unfilled. Asking and waiting for your yes is the session's part: the script cannot tell who typed it. Answering "never", or setting `pack_learnings` to `off` under `laravel` in `.ai/skills-profile.json`, turns reporting off, and nothing more is collected.

Before a learning is stored, paths, domains, URLs outside public documentation hosts, IP addresses, email addresses and token-like strings are removed. Names, and hosts under less common domain endings, are not caught automatically: read the preview, you decide what is posted. A report also carries the pack, Laravel and Boost versions from your `composer.lock` and the name of the skill or agent involved.

### The local queue

Learnings wait in `.ai/pack-learnings.jsonl` in your project, which `claude-skills:setup --pack-learnings=report|off`, and the first queued learning, add to `.gitignore`. The queue is never sent without your yes, and posted entries leave it. Delete the file at any time.

## Removal

You can edit or delete your own comments on GitHub yourself. To have a report removed that you posted as an issue, open a new issue asking for the removal of that issue number (no need to repeat its content), or contact the maintainer through the GitHub profile [github.com/michtio](https://github.com/michtio). The maintainer deletes it within one month.

## Who is responsible

The maintainer of the pack is michtio ([github.com/michtio](https://github.com/michtio)). The maintainer receives nothing until you post a report; what you post is public on GitHub.
