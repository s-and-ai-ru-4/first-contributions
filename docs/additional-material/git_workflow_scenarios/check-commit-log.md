# Check commit log

In order to check commits log for a branch, or, a file, following command can be used:

`git log [options] [path]`

The output of this command is given in reverse chronological order by default.

## Command output example
```
$ git log
commit e3fabb30ab536bd5876461d8a749301a321e714f (HEAD -> check-commit-log-ko, upstream/main, origin/main, origin/HEAD, main)
Author: Dan Yunheum Seol <yunheum.seol@mail.mcgill.ca>
Date:   Tue Jun 4 01:07:25 2024 -0400

    Add dan-seol to Contributors list (#84962)

commit 4af4ec8a56e057ce8768af77eda528453974d0bc
Author: Edgar Humberto Tijerina Tamez <168693312+EdgarHTT@users.noreply.github.com>
Date:   Mon Jun 3 23:06:05 2024 -0600

    Add Edgar Tijerina to Contributors list (#84961)
```


## Command variations and options 
- In order to perform the commits reachable from a particular commit ids: <i>(In this case, `foo` and `bar`)</i><br>
    `git log foo bar ` 
- It is also possible to remove the commits reachable from a given commit id by adding a `^` in front of commit id: <i>(In this case, `baz`)</i><br>
    `git log foo bar ^baz`
- Commit log for a particular file: <br> 
    `git log --all <filename>`
- Limit number of commits in log: <i>(In this case, `5`)</i><br> 
    `git log -n 5`

## Recover a topic branch that moved back one commit

In a temporary repository, suppose `topic` pointed at C, the commit that
added `todo.txt`, and was accidentally reset to B. `git log -- todo.txt`
is now empty on `topic`. If C is still reachable from `main`, find the
recovery point with:

```bash
git switch topic
git log --all --oneline -- todo.txt
recovery=$(git log -1 --format=%H main -- todo.txt)
git show "${recovery}:todo.txt"
```

After verifying the commit and file contents, restore the local topic
branch and check that it has the recovered tree:

```bash
git reset --keep "$recovery"
git rev-parse HEAD^{tree} "${recovery}^{tree}"
git status --short
```

The two tree IDs should match and the status output should be empty in
this exercise. `git log --all` can find commits reachable from refs. It
cannot recover edits that were never committed. If no ref reaches the
missing commit, consult `git reflog` while its entry is still available.

## Refer
- [Official documentation](https://git-scm.com/docs/git-log)
