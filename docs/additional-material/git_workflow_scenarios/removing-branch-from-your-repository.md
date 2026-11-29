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

## Worked Teaching Exercise: Predicting and Verifying Branch Deletion

To build a deep understanding of Git branch deletion, consider the following exercise.

### Exercise Scenario

Suppose your local repository has:
- `main` branch containing commits `A` -> `B` -> `C` (where `C` adds `todo.txt`).
- A feature branch `topic` pointing to commit `B` (which contains `notes.txt`).

```text
A --- B (topic)
       \
        C (main, HEAD)
```

### Prediction Question

Before running any command, predict what will happen when you execute:
```bash
git checkout main
git branch -d topic
```

1. **Ref State**: Will Git allow `git branch -d topic` (safe delete) without forcing `-D`? Which reference in `.git/refs/heads/` will change?
2. **Object Store**: Will the underlying commit `B` object be removed from Git's object database?
3. **Index & Worktree**: Will any file contents in the working directory change on `main`?

### Execution and Observed Result

Run the commands:
```bash
$ git checkout main
Already on 'main'

$ git branch -d topic
Deleted branch topic (was <commit-B-sha>).
```

### Explanation of the Result

1. **Reference (`ref`) Removed**:
   `git branch -d` operates safely by verifying reachability. Because commit `B` is an ancestor of `main` (commit `C`), all history on `topic` is already contained in `main`. Git successfully removes the ref `refs/heads/topic`.
2. **Commit Object Preserved**:
   The commit object `B` is **not deleted**. In Git, deleting a branch pointer only removes the label pointing to the commit. Commit `B` remains reachable as an ancestor of commit `C` through `refs/heads/main`.
3. **Index and Working Tree Unchanged**:
   The current branch `main` was already checked out. Its index and working tree (containing `notes.txt` and `todo.txt`) remain completely clean and untouched.

Now, you know how to tidy your branches.
With time, many commits will be added to my public repo. And the main branches of your local machine and of your GitHub fork won't be up-to-date. So in order to keep your repositories synchronized with mine, follow the steps below.

#### [Keeping your fork synced with the repository](keeping-your-fork-synced-with-this-repository.md)
