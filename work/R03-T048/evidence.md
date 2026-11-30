# R03-T048 Verification Evidence

- **Git version**: `git version 2.54.0 (Apple Git-157)`
- **Python version**: `3.14.7`
- **Author**: `Course Student <student@example.invalid>`

## Checks

- `guide_test_passes_and_cleans_tempdir`: PASS (input: `python3 tests/guides/test_undoing_a_commit.py`; expected: exit 0 and 0 leftover temp directories)
- `omitting_decisive_reset_fails_and_cleans_tempdir`: PASS (input: `python3 tests/guides/test_undoing_a_commit.py --omit-reset`; expected: non-zero exit and 0 leftover temp directories)
- `child_failure_propagates`: PASS (input: `python3 tests/guides/test_undoing_a_commit.py (with failing git child exit 42)`; expected: non-zero exit propagating child failure)
- `direct_state_assertions`: PASS (input: `test_undoing_a_commit.run_all(omit_reset=False)`; expected: unstage_single_file count==5 and hard_reset_two_commits HEAD==C, topic==B)
