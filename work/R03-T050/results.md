# R03-T050 check results

## Inputs and expected results

The temporary repository uses the author Course Student <student@example.invalid>. Commit A creates notes.txt with alpha, B appends beta, and C adds todo.txt with one. Each value ends with a newline. The topic branch starts at B.

Stage one edit and then make another worktree edit on topic. Expect version checking and writing isolated global identity to leave HEAD, refs, ancestry, index, working file and status unchanged.

## Actual results

Command: `python3 work/R03-T050/check.py`

```text
Python 3.15.2
git version 2.50.1 (Apple Git-155)
Input: main contains A, B, C; topic points at B.
PASS: the isolated global configuration gained name and email.
PASS: HEAD, refs, ancestry, index, working copy and MM status stayed identical.
```
