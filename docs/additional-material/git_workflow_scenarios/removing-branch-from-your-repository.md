# Remove a branch from your repository

If you have followed the tutorial up-to-now, our `<add-your-name>` branch has finished its purpose, it is time to delete it from your local machine's repo. This isn't necessary, but the name of this branch shows its rather special purpose. Its life can be made correspondingly short.

First, let's merge your `<add-your-name>` to your main, so to go to your main branch:
```
git checkout main
```

Merge `<add-your-name>` to main:
```
git merge <add-your-name> main
```

Remove `<add-your-name>` on your local machine's repo:
```
git branch -d <add-your-name>
```

You have now deleted your local machine's `<add-your-name>` branch and everything looks neat and tidy.
Though, at this point, you should still have the `<add-your-name>` branch in your GitHub fork. However, before you delete this, remember that you have sent a "Pull request" to my repo from this remote branch. So unless I've already merged it, don't delete this branch.

However, if I have merged your branch and you want to delete the remote branch, use:
```
git push origin --delete <add-your-name>
```

Now, you know how to tidy your branches.
With time, many commits will be added to my public repo. And the main branches of your local machine and of your GitHub fork won't be up-to-date. So in order to keep your repositories synchronized with mine, follow the steps below.

#### [Keeping your fork synced with the repository](keeping-your-fork-synced-with-this-repository.md)

---

## Local vs. Remote Branch References and Deletion Semantics

When deleting branches, it is essential to distinguish between local branch references (`refs/heads/<branch>`) and remote tracking references (`refs/remotes/origin/<branch>`).

### 1. Behavior When Currently on the Branch to Delete

If you are currently checked out on the feature branch (for example, `topic`):
```bash
git branch
# * topic
#   main
```
Attempting to delete the active branch will fail:
```bash
git branch -d topic
# error: cannot delete branch 'topic' used by worktree at '...'
```
Git forbids deleting the currently checked out branch because `HEAD` points to `refs/heads/topic`. To proceed, you must switch away to another branch such as `main`:
```bash
git checkout main
```

### 2. Merging and Deleting the Local Branch Reference

Once on `main`, merge the topic branch if needed:
```bash
git merge topic
```
Then safely delete the local branch reference:
```bash
git branch -d topic
# Deleted branch topic (was <commit-hash>).
```
* **Intended ref changed:** `refs/heads/topic` is deleted from your local repository.
* **Unrelated refs fixed:** `refs/heads/main` remains untouched at its current commit. Any remote tracking branch (`refs/remotes/origin/topic`) remains untouched in the remote tracking namespace.

### 3. Deleting the Remote Branch Reference

To delete the branch on your remote repository (e.g. your GitHub fork):
```bash
git push origin --delete topic
```
* **Intended ref changed:** `refs/remotes/origin/topic` is deleted.
* **Unrelated refs fixed:** `origin/main` and all other remote branches remain completely unchanged.

### Automated Verification

An automated verification test script for branch removal behavior in an isolated temporary Git repository is available at:
```bash
python3 work/R03-T024/check.py
```

