# Revert a commit

To revert a commit simply means to create a brand new commit that undoes all
the changes made in a previous one. It is like doing a ```CTRL + Z ``` on git.

Reversion is made easier in git because every commit you push to your remote repository has a unique alphanumeric key known as SHA(Secure Hash Algorithm) tied to it.
So this means you can revert any commit as long as you have the SHA.
But then, you have to be careful to reverse orderly so as not to mess your repository up.


To pick out the SHA of the specific commit we want to undo, a log of all the commits we have made so far would come in handy.
To get this, we would run the command:
```git log --oneline ```
Running the ```git log``` command alone would also give us the SHAs (in long form)
However using the ```--oneline ``` flag tells git that we want it displayed in a concise (one line) manner for easy read.

The first 7 characters displayed when you run this command is called the abbreviated commit hash.

For example, here is what I get when I run ```git log --oneline ``` on this repository:
```
389004d added spacing in title
c1b9fc1 Merge branch 'master' into tutorials
77eaafd added tutorial for reverting a commit
```

So this shows that with ```git log --oneline```, we can fetch a list of all the commits made on the repository together with the first 7 characters of its SHA.

Now, Let's assume I want to undo my commit of "added spacing in title", here are the steps I would take:

*   Copy the SHA of the commit which, in this case is ```389004d```
*   Then, run the command ```git revert 389004d```

This would pop open my text editor and prompt me to edit the commit message.
You can decide to leave the commit message as the default git message which starts with the word `Revert`
or you can also decide to customize the message to your liking.

*   Next, I will save and close the text editor.
*   Return to the command line.
*   Run ```git push origin <branch-name>``` to push the reverted changes to Github.

And that is it, the change would be undone. In this case,  my repository would be reverted to how it looked like in ```c1b9fc1```

---

## Recovering from an Accidental Revert (Recovery Guide)

What happens if you accidentally run `git revert` on the wrong commit, or later realize that you actually need the reverted changes back?

Because Git never destroys committed history during a revert, the operation is completely reversible. Here are the standard documented recovery mechanisms:

### 1. Identifying the Recovery Point

First, inspect your commit history to find the SHA of the revert commit:
```bash
git log --oneline -5
```
Or view the reference log to see your recent operations:
```bash
git reflog
```

### 2. Restoring the Original State

Depending on whether your accidental revert has already been pushed to a remote repository, choose one of the following approaches:

#### Method A: Reverting the Revert (Best Practice for Pushed Commits)
If you already pushed the revert commit to your remote branch (such as GitHub), do not rewrite history. Instead, revert the revert commit itself:
```bash
# Revert the revert commit to reinstate the original changes
git revert <revert-commit-hash>
```
Git will create a new commit that restores the exact file tree and contents of your original changes without breaking the branch history for collaborators.

#### Method B: Resetting the Revert (For Local / Unpushed Commits Only)
If you have **not** pushed the revert commit to a remote repository yet, you can cleanly undo the revert commit:
```bash
# Undo the latest revert commit and restore the previous state
git reset --hard HEAD~1
```
Alternatively, you can restore to Git's pre-operation marker:
```bash
git reset --hard ORIG_HEAD
```

### 3. Verification

After performing the recovery, verify that your files and branch tree are restored:
```bash
# Check the latest commit in your log
git log -1

# Verify working tree cleanliness
git status

# Check the file contents to confirm your code is restored
cat <filename>
```

### What Cannot Be Recovered by this Method

* **Uncommitted working tree changes:** If you use destructive reset commands (`git reset --hard`) while you have untracked or uncommitted modifications in your working tree, those uncommitted edits cannot be recovered through `reflog` or `git revert`. Always stash (`git stash`) or commit any ongoing work before running reset operations.
* **Expired reflog entries:** Commits unreachable by any branch that exceed the reflog expiration window (default 30–90 days) and are pruned by `git gc` cannot be recovered.

### Automated Verification

An automated test script verifying this recovery procedure in a temporary Git repository is available at:
```bash
python3 work/R03-T023/check.py
```

