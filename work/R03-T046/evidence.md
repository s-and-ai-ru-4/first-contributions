# R03-T046 Verification Evidence

- **Git version**: `git version 2.54.0 (Apple Git-157)`
- **Python version**: `3.14.7`
- **Author**: `Course Student <student@example.invalid>`

## Checks

- `violated_precondition_dirty_worktree_fails`: PASS (input: `dirty notes.txt + git revert --no-edit 3b88632`; expected: non-zero exit (dirty working tree / local changes conflict); HEAD stays at C)
- `repaired_after_stash_succeeds`: PASS (input: `git stash push -m wip && git revert --no-edit 3b88632`; expected: exit 0; HEAD advances past C; notes.txt=='alpha\n'; todo.txt=='one\n')
