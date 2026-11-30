# R03-T053 check results

## Inputs and expected results

The temporary repository uses the author Course Student <student@example.invalid>. Commit A creates notes.txt with alpha, B appends beta, and C adds todo.txt with one. Each value ends with a newline. The topic branch starts at B.

Fast-forward topic to C, then simulate an accidental reset to B. Expect git log to find C on main and the restored topic tree to contain todo.txt again.

## Actual results

Command: `python3 work/R03-T053/check.py`

```text
Python 3.15.2
git version 2.50.1 (Apple Git-155)
Input: main contains A, B, C; topic points at B.
PASS: after resetting topic to B, log found C and topic recovered its exact tree.
PASS: todo.txt contains one line, main stayed fixed, and the worktree is clean.
```
