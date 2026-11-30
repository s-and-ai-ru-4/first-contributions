# R03-T047 Verification Evidence

- **Git version**: `git version 2.54.0 (Apple Git-157)`
- **Python version**: `3.14.7`
- **Author**: `Course Student <student@example.invalid>`

## Checks

- `prereq_local_config_only`: PASS (input: `git config --local user.name/email with GIT_CONFIG_GLOBAL=/dev/null`; expected: local author set to Course Student <student@example.invalid>; global untouched)
- `prereq_repo_state_and_branch`: PASS (input: `git rev-parse --is-inside-work-tree && git branch --show-current && git rev-list --count main`; expected: inside work tree == true, branch == main, commit count == 3)
- `prereq_staged_changes_and_git_reset`: PASS (input: `stage notes.txt edit then git reset ce477cf`; expected: HEAD moves to B; staging area cleared; working-tree edits preserved)
- `clean_state_plus_local_config_enables_revert`: PASS (input: `clean worktree + git revert --no-edit ce477cf`; expected: revert commit authored by Course Student <student@example.invalid>; notes.txt=='alpha\n')
