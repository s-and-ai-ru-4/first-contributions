# R03-T045 Verification Evidence

- **Git version**: `git version 2.54.0 (Apple Git-157)`
- **Python version**: `3.14.7`
- **Author**: `Course Student <student@example.invalid>`

## Checks

- `unquoted_git_add_fails`: PASS (input: `git add release notes.txt`; expected: non-zero exit with pathspec error for 'release')
- `rebase_preserves_spaced_paths`: PASS (input: `git add "release notes.txt" "sample data/summary.txt" && git commit && git rebase main`; expected: topic rebased onto C with spaced paths intact in tree)
- `checkout_spaced_path_quoting`: PASS (input: `git checkout -- "release notes.txt"`; expected: unquoted fails; quoted restores 'v1.0 initial notes\n')
- `checkout_filename_vs_revision_ambiguity`: PASS (input: `git checkout topic vs git checkout -- topic`; expected: without -- keeps dirty file (resolves branch); with -- restores file)
