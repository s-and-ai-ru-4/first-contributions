# Reset a branch

```reset``` is the command which can be used when we want to reset the repository with respect to a commit or a branch. A reset, as the name suggests, discards everything on the base(current) branch and makes it exactly same as the branch with which we chose to reset the base branch (calling it as origin branch). This essentially means, that we will have a copy of the origin branch with the name of base branch.<br/>
However, the question is, why don't we just delete the base branch and checkout a new branch with the name of base branch from origin branch. Technically, it will have the same effect as resetting but in some industrial situations we do not have the access to delete a branch, or we can not delete a branch as it will hamper/disrupt a CI/CD pipeline or maybe an ongoing workflow. Hence, to avoid such situations which can lead to downtimes, we suggest using `git reset` whenever we want to reset a particular branch.

## The Command

Its very easy to execute a git reset for branch.
```
git reset <base_branch> <origin_branch>
```

An example could be:
```
git reset stage master --hard
```
The above command will reset the `stage` branch with `master` and therefore make `stage` exactly same as `master`.
You must be wondering about why `--hard` flag is used? This is to ignore all the changes which are or will be staged before/after the reset.

## Prerequisites Checklist

Before resetting a branch, make sure the following preconditions are met:

1. **Current Branch (`HEAD`)**:
   `git reset` acts on the currently checked-out branch. You must check out the branch you intend to reset first:
   ```bash
   git checkout <branch-to-reset>
   ```
2. **Working Tree and Staged Changes**:
   Running `git reset --hard` will permanently discard any uncommitted or staged changes in your working tree. Check your working tree status before resetting:
   ```bash
   git status
   ```
   If you have uncommitted changes you want to keep, save them using `git stash` or commit them to a separate branch.
3. **Valid Target Reference**:
   Ensure the target branch or commit you want to reset to (e.g. `main` or `origin/main`) exists and is accessible locally:
   ```bash
   git rev-parse <target-branch>
   ```
4. **Configuration Scoping**:
   Ensure test or repository-specific settings are scoped locally (`.git/config`) rather than modifying global user configurations.

## Minimal Setup and Execution Example

Here is a minimal, reproducible example showing how to reset branch `topic` to match branch `main`:

```bash
# 1. Switch to the branch you want to reset
git checkout topic

# 2. Verify that the working directory is clean
git status

# 3. Reset the current branch to match the target branch (main)
git reset --hard main

# 4. Verify that the branch ref now matches the target
git log -1
```

