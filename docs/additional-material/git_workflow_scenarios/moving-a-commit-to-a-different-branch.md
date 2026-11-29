# Moving a commit to a different branch
What if you commit a change, and then realize that you committed to a different branch?
How can you change that? This is what this tutorial covers.

## Moving the latest commits to an existing branch
To do this, type:

```git reset HEAD~ --soft``` - Undoes the last commit, but leaves the changes available.  
```git stash``` - Records the state of the directory.  

```git checkout name-of-the-correct-branch``` - Switches to another branch.
```git stash pop``` - Removes latest stashed state.  
```git add .``` - Or try adding individual files.  
```git commit -m "your message here"``` - Saves and Commits the changes.  

Now your changes are on the correct branch


### Moving the latest commits to a new Branch
To do this, type:  
```git branch newbranch``` -  Creates a new Branch. Saving all the Commits.  
```git reset --hard HEAD~#``` - Move the current branch back by # commits. Remember, these commits will be gone from it  
```git checkout newbranch``` - Goes to the branch you created. It will have all the commits.  

Remember: Any changes not committed will be LOST.

---

## Recovering from Mistakes During Commit Movement (Recovery Guide)

When moving commits between branches, mistakes can easily happen:
1. **Accidental Hard Reset (`git reset --hard`):** You intended to run `git reset HEAD~ --soft`, but accidentally typed `git reset --hard HEAD~`, discarding working tree changes and removing the commit from your current branch.
2. **Lost Commit Pointer:** You reset the original branch or jumped branches and lost track of the original commit SHA.

Fortunately, Git maintains an internal log of reference updates via the **Reference Log (`reflog`)** and automatically stores pre-reset tips in `ORIG_HEAD`.

### 1. Identifying the Recovery Point

To inspect prior commit positions and locate the commit SHA before the reset occurred:

```bash
git reflog
```

Or view the commit referenced right before the reset:
```bash
git log ORIG_HEAD -1
```

### 2. Restoring the Original State

To undo an accidental reset or restore your branch to its exact pre-operation state:

- **Using `ORIG_HEAD` (Immediate Recovery):**
  ```bash
  git reset --hard ORIG_HEAD
  ```

- **Using the Reflog SHA (Specific Recovery Point):**
  ```bash
  # Identify target commit from reflog (e.g., HEAD@{1})
  git reset --hard HEAD@{1}
  ```

### 3. Verification

Verify that your commits, file contents, and branch ancestry are completely restored:
```bash
# Check the commit history
git log -1

# Verify file status and working tree integrity
git status
```

### What Cannot Be Recovered by this Method

- **Uncommitted working directory changes:** `git reset --hard` overwrites the working tree. Any changes that were never added to the index (`git add`) or committed to a Git object cannot be recovered via `reflog`.
- **Pruned / Expired Reflog Entries:** Commits that are pruned after expiring (default `gc.reflogExpireUnreachable` = 30 days) or purged by explicit garbage collection (`git gc --prune=now`).

### Automated Verification

To verify this recovery procedure automatically in an isolated test repository:
```bash
python3 work/R03-T033/check.py
```

