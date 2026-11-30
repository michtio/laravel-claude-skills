# Gated build, the orchestrator's checkout and sibling builds

Two rules for the main session that runs SKILL.md, beside the gate flow: where it reads other refs while a builder may continue, and when a package tests against a sibling another builder is changing.

## The checkout

- Never change the checkout of a repository whose builder may be resumed: no `git checkout`, `git switch` or detached HEAD there, not even for a moment, since the resumed builder finds its slice files gone. Read another ref with `git show <ref>:<path>`, or run what needs a whole tree (a budget script on a builder's branch) in a temporary worktree outside the repository (`git worktree add --detach <dir> <ref>`, removed afterwards). When the checkout was changed anyway, restore exactly the branch that was checked out (recorded at step 1.6), never a default branch, before the builder resumes.

## Sibling builds

- A consumer that requires a sibling package through a Composer path repository tests whatever the sibling's working tree holds, so schedule the consumer's runs (its build, gate reruns and reviews) and the sibling's build apart, one after the other, never at the same time; a consumer run that cannot wait uses a pinned sibling ref (a worktree of the sibling at that ref) and says so in the report.
