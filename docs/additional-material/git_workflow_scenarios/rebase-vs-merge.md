# Rebase vs Merge

When contributing to open-source projects, it’s important to understand how to integrate your changes cleanly.  
Two common ways to bring updates from one branch into another are **merge** and **rebase**.


## What Is Rebase?

**Rebasing** replays your commits from one branch on top of another — effectively moving your work to start from the tip of another branch.  
This creates a **linear and clean commit history** without merge commits.

### Example

```bash
# Switch to your feature branch
git switch feature_branch

# Rebase your feature branch on top of main
git rebase main
```

Alternatively, 
```bash
git checkout <your-branch> 
git rebase <branch-you-want-to-copy-changes-from>
```
> `git switch <branch>` and `git checkout <branch>` both switch branches, but `switch` is newer and more user-friendly.

---
Both merge and rebase are used to integrate changes from one branch into another. 

**Merging** combines the histories of two branches by creating a new **merge commit**. It **preserves the true sequence of events**, showing exactly how and when branches diverged and rejoined. 

```bash
*   b576e33 (HEAD -> main) Merge branch 'feature' into main
|\
| * 22c5476 C4
| * b1a9c33 C3
* | f2a4d33 C2 (branch - 'feature')
|/
* c9f0a10 C1 (main)
```

**Rebasing**, on the other hand, **reapplies your commits** on top of another branch’s latest state. This effectively **keeps the commit history linear and clean**, as if all your work happened sequentially after the commits on the target branch. 

```bash
* e4d2b3c (HEAD -> feature) C4
* 3f68a71 C3 (branch - 'feature')
* f2a4d33 C2
* c9f0a10 C1 (main)
```

``` bash
# This command will display an ASCII-style commit graph directly in your terminal.
# It shows commit history in a tree-like structure.
git log --graph --oneline --all
```

## Merge vs Rebase

| **Feature**     | **Merge**                                      | **Rebase**                                  |
|------------------|------------------------------------------------|---------------------------------------------|
| **History**      | Preserves the true chronological history       | Creates a linear history                    |
| **Extra Commits**| Adds an extra merge commit                     | No extra commits                            |
| **Readability**  | Can become cluttered with merge commits        | Easier to read and follow                   |
| **Use Case**     | Ideal for public branches (e.g., `main`)       | Ideal for personal or feature branches      |


## Important Rule
**Never rebase a public/shared branch (like main).**
Rebasing rewrites commit history, which can cause problems for collaborators who have already based work on those commits.
Always rebase your personal or feature branch **onto main**, not the other way around.

> If the branch is shared — use merge.
> If the branch is personal — use rebase.


## Git Configuration Options
You can tell Git whether to merge or rebase when pulling updates:

```bash
# Always merge (default behavior)
git config pull.rebase false

# Always rebase by default (recommended for linear history)
git config --global pull.rebase true
```

**NOTE: Setting the global option ensures your local branches stay clean and linear without unnecessary merge commits.**

## Handling Paths with Spaces and Ambiguous Names

When your feature branch includes files or directories with spaces—such as `"release notes.txt"` or a `"sample data"` directory—always quote paths so the shell passes each path as a single argument to Git:

```bash
# Switch to your feature branch
git switch feature_branch

# Unquoted paths split on spaces and fail:
git add release notes.txt
# fatal: pathspec 'release' did not match any files

# Quote paths to preserve spaces:
git add "release notes.txt" "sample data/summary.txt"
git commit -m "Add release notes and sample data"

# Rebase onto main; quoted/spaced paths in commits replay intact
git rebase main
```

### Using `--` with `git checkout` (Filename vs. Revision Ambiguity)

Unlike `git switch` (which only accepts branch names), `git checkout` accepts both branch/commit names and file paths. Use `--` before file paths to separate revisions from pathspecs, and quote any path with spaces:

```bash
# Unquoted checkout splits on spaces:
git checkout -- release notes.txt
# error: pathspec 'release' did not match any file(s) known to git

# Quoted with -- acts on the intended file:
git checkout -- "release notes.txt"

# Checkout a directory with spaces from another branch without switching branches:
git checkout main -- "sample data"
```

If a tracked file happens to share a name with a branch (for example, both a branch and a file named `topic`), omitting `--` causes `git checkout` to resolve the name as a **branch/revision** rather than the file:

```bash
# Resolves as the branch 'topic', leaving local edits in the file 'topic' untouched:
git checkout topic
# M       topic
# Already on 'topic'

# Forces Git to treat 'topic' as a file path and restore it:
git checkout -- topic
```

> Using `git switch <branch>` for branches and `git restore <path>` (or `git checkout -- "<path>"`) for files avoids this ambiguity altogether.


