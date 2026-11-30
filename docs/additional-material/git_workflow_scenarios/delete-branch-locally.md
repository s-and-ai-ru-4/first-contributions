# Deleting a locally created Branch

This will be handy when you accidentally misspelled a branch name.

This can be done in *3* ways

```
git branch -D <branch_name>
```

```
git branch --delete --force <branch_name>  # Same as -D
```

```
git branch --delete  <branch_name>         # Error on unmerge
```

-D stands for --delete --force which will delete the branch even it's not merged (force delete), but you can also use -d which stands for --delete which throws an error respective of the branch merge status...

## Handling Paths and Quoting with Branch Deletion

When managing branches in repositories containing files or folders with spaces—such as `"release notes.txt"` or directory `"sample data"`—quoting and parameter separation prevent argument misinterpretation and shell word-splitting.

### 1. Quoting Arguments with Spaces
If a branch name contains spaces, always quote the branch name:
```sh
git branch -D "feature/release notes"
```
Without quotes, the shell splits the argument into two separate branch targets:
```sh
git branch -D feature/release notes
# Error output:
# error: branch 'feature/release' not found.
# error: branch 'notes' not found.
```

### 2. Disambiguating Revisions and Paths Using `--`
When operating across branches and interacting with paths that have spaces, use double quotes for the path and the `--` separator to avoid revision-versus-path ambiguity:
```sh
# Delete local branch topic
git branch -D topic

# Check out or inspect files with spaces using '--'
git checkout -- "release notes.txt"
git log -n 1 -- "sample data"
```
