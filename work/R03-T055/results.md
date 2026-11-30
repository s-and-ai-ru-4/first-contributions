# R03-T055 check results

## Inputs and expected results

The temporary repository uses the author Course Student <student@example.invalid>. Commit A creates notes.txt with alpha, B appends beta, and C adds todo.txt with one. Each value ends with a newline. The topic branch starts at B.

Stage an edit with user.useConfigOnly enabled and no configured email. Expect a nonzero exit, unchanged branch and index, and a successful retry after setting the repository email.

## Actual results

Command: `python3 work/R03-T055/check.py`

```text
Python 3.15.2
git version 2.50.1 (Apple Git-155)
Input: main contains A, B, C; topic points at B.
Observed missing-identity exit code: 128
PASS: failed commit kept the index and refs intact.
PASS: setting only the local email committed the staged tree with the expected identity.
```
