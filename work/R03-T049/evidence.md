# R03-T049 Verification Evidence

- **Git version**: `git version 2.54.0 (Apple Git-157)`
- **Python version**: `3.14.7`
- **Author**: `Course Student <student@example.invalid>`

## Checks

- `ref_state_after_revert`: PASS (input: `git revert --no-edit be0debf`; expected: new commit R (parent C, subject starts with 'Revert '), count==4, topic==B, origin/main==C)
- `object_level_changes_verified`: PASS (input: `git rev-parse HEAD^{tree} HEAD:notes.txt HEAD:todo.txt`; expected: tree_r != tree_c; notes.txt blob == A's blob; todo.txt blob == C's blob)
- `index_and_worktree_state_verified`: PASS (input: `git diff --cached --name-only && git status --short`; expected: clean index & worktree; notes.txt=='alpha\n'; todo.txt=='one\n')
- `push_to_file_remote_succeeds`: PASS (input: `git push origin main (file:///private/var/folders/rd/01sy1qv16d13qyq_fz4zk8vh0000gn/T/r03-t049-qodm4fx5/origin.git)`; expected: fast-forward push exits 0; bare origin refs/heads/main == R)
