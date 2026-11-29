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

---

## State Transition: Rebase vs Merge (Internal Git State)

When executing `git rebase` or `git merge`, Git modifies internal references (`HEAD`, branch pointers), commit ancestry, the index (staging area), and the working tree.

### Scenario Setup

Consider a repository with `main` at Commit C (`todo.txt`), and a feature branch `topic` created at Commit B (`notes.txt`):

```text
Commit A (notes.txt: "alpha\n")
   ↓
Commit B (notes.txt: "alpha\nbeta\n")  ← refs/heads/topic (fork point)
   ↓                                       \
Commit C (todo.txt: "one\n") [main]         → Commit D (topic.txt: "feature work\n") [topic, HEAD]
```

---

### Before Rebase State

```text
Refs & HEAD:
  HEAD             -> refs/heads/topic
  refs/heads/topic -> Commit D (parent: Commit B)
  refs/heads/main  -> Commit C (parent: Commit B)

Index & Working Tree:
  Staged Files     : Clean (matches Commit D)
  Working Tree     : notes.txt ("alpha\nbeta\n"), topic.txt ("feature work\n")
```

---

### Executing the Rebase

```bash
# Switch to feature branch
git switch topic
# or: git checkout topic

# Rebase feature branch on top of main
git rebase main
```

---

### After Rebase State (Transition Result)

```text
Commit Graph:
Commit A -> Commit B -> Commit C (main) -> Commit D' (topic, HEAD)

Refs & HEAD:
  HEAD             -> refs/heads/topic
  refs/heads/topic -> Commit D' (new SHA; parent: Commit C)
  refs/heads/main  -> Commit C (unchanged)

Index & Working Tree:
  Staged Files     : Clean (matches Commit D')
  Working Tree     : notes.txt ("alpha\nbeta\n"), todo.txt ("one\n"), topic.txt ("feature work\n")
```

### State Transition Summary Table

| Git Component | Before Rebase (`git switch topic`) | After Rebase (`git rebase main`) | Verification Command |
| :--- | :--- | :--- | :--- |
| **HEAD** | Points to `refs/heads/topic` | Points to `refs/heads/topic` | `git symbolic-ref HEAD` |
| **Topic Ref** | Points to Commit D (parent B) | Points to new Commit D' (parent C) | `git rev-parse refs/heads/topic` |
| **Main Ref** | Points to Commit C | Points to Commit C (untouched) | `git rev-parse refs/heads/main` |
| **Ancestry** | `HEAD~1` is Commit B | `HEAD~1` is Commit C | `git rev-parse HEAD~1` |
| **Working Tree** | `notes.txt`, `topic.txt` | `notes.txt`, `todo.txt`, `topic.txt` | `git ls-files` / file existence |
| **Index Status** | Clean (`git status --porcelain` empty) | Clean (`git status --porcelain` empty) | `git status --porcelain` |

---

### Automated Verification

An automated check reproducing this exact state transition is implemented in [`work/R03-T032/check.py`](../../work/R03-T032/check.py). Run it using:

```bash
python3 work/R03-T032/check.py
```


