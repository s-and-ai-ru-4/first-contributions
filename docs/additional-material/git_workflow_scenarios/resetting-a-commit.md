# Reset a commit

```reset``` is the command which can be used when we want to move the repository back to a previous commit, discarding any changes made after that commit.<br/>
The main difference between resetting and reverting a commit is that git reset ```unstages a file and bring our changes back to the working directory``` 
and git revert ```removes the commits from the remote repository```. <br/>

## Prerequisites

Before running `git reset` or `git revert`, verify the following four conditions:

- **Repository state**: You are inside an initialized Git repository (`git rev-parse --is-inside-work-tree` returns `true`) with commit history present (`git log --oneline`).
- **Current branch**: You are on the intended branch rather than a detached `HEAD` (`git branch --show-current`). Only use `git reset` on local, unpushed commits; use `git revert` for commits already shared on a remote branch.
- **Staged changes**: Check `git status --short` and `git diff --cached --name-only`. `git reset <commithash>` (default `--mixed` mode) clears the staging area and leaves changes in your working directory, whereas `git revert <commithash>` requires no conflicting staged or uncommitted edits to files touched by the commit.
- **Required config**: A local author identity (`user.name` and `user.email`) must be set in the repository (or inherited) so `git revert` can create a new revert commit.

### Minimal Setup and Pre-Check Example

```bash
# 1. Verify repository state, current branch, and staged changes
git rev-parse --is-inside-work-tree
git branch --show-current
git status --short

# 2. Configure local author identity if not already set (leaves global config untouched)
git config --local user.name "Course Student"
git config --local user.email "student@example.invalid"

# 3. Inspect recent commit hashes before choosing a target
git log --oneline
```

```git reset``` can be achieved using following commands:
- The following command will give summary of all the commits using following two parameters:
   
     - The first seven characters of the commit hash - this is what we need to refer to in our **reset** command.
     - the commit message
  
   ```
   git log --oneline
   ```
 
   
- One can reset repository back to the specific commit using following command: <br />
  ```git reset commithash```
  where commithash being the first 7 characters of the commit hash we found in the log
