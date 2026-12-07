## Summary

What this PR changes and why, in a few bullets.

## Spec

- Spec: `internal-docs/specs/YYYY-MM-DD-<slug>/` (a one-line fix or chore may skip it; say so)
- Slice: the slice id from `plan.md`
- R ids: the requirements this PR covers, for example R1, R4

## Type

- [ ] New skill or reference file
- [ ] Skill or reference content fix
- [ ] Agent change
- [ ] Setup command (`claude-skills:setup`, PHP under `src/`)
- [ ] Scripts, checks and evals
- [ ] Documentation or README
- [ ] CI or repo maintenance

## Checklist

- [ ] The slice's gate tests are committed first, in their own `test(gate):` commits, and pass
- [ ] `sh scripts/check.sh` is green
- [ ] `ddev exec vendor/bin/pest` is green when `src/` or `tests/` changed
- [ ] Every claim is checked against the current Laravel release's source or the official docs
- [ ] New skills and agents are added to the issue form dropdowns in `.github/ISSUE_TEMPLATE/`
- [ ] Placeholder names only (`Acme`, `my-package`), no real client, vendor or person names
- [ ] A `CHANGELOG.md` entry under Unreleased follows the changelog rules, when users of the pack see the change

## Notes

Anything else reviewers should know.
