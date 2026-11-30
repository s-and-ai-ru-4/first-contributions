# Reset a commit

```reset``` is the command which can be used when we want to move the repository back to a previous commit, discarding any changes made after that commit.<br/>
The main difference between resetting and reverting a commit is that git reset ```unstages a file and bring our changes back to the working directory``` 
and git revert ```removes the commits from the remote repository```. <br/>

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

## Troubleshooting: Command Fails with Uncommitted Local Changes

- **Triggering state**: A tracked file (for example, `notes.txt`) has uncommitted modifications in your working directory or staging area, and you run `git revert <commithash>` on a commit that also changed that file.
- **Error category**: Dirty working tree / uncommitted local changes conflict. Git aborts with a non-zero exit status rather than overwriting your uncommitted edits.
- **Smallest correction**: Save your local edits temporarily with `git stash` (or commit them first) so the working tree is clean, then run `git revert`:

  ```bash
  git stash
  git revert <commithash>
  ```

  Once the revert commit is created, you can restore your stashed work with `git stash pop` if you still need it. (By contrast, `git reset <commithash>` uses `--mixed` mode by default, moving the branch pointer and resetting the staging area while leaving working-directory edits intact—so use `git reset` only on local, unpushed history.)

