# R03-T052 check results

## Inputs and expected results

The temporary repository uses the author Course Student <student@example.invalid>. Commit A creates notes.txt with alpha, B appends beta, and C adds todo.txt with one. Each value ends with a newline. The topic branch starts at B.

Squash A and B while topic is checked out. Expect a single commit on topic, an unchanged topic tree, and an unchanged main ref. No remote is configured.

## Actual results

Command: `python3 work/R03-T052/check.py`

```text
Python 3.15.2
git version 2.50.1 (Apple Git-155)
Input: main contains A, B, C; topic points at B.
PASS: topic has one commit with the same tree. Main is unchanged.
PASS: HEAD points to topic, no remote refs exist, and the worktree is clean.
```
