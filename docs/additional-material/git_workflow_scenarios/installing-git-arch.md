# Installing Git on Arch Linux

To install Git on Arch Linux, you can use the package manager pacman. First, open a terminal and update the system with the following command:

```shell
$ sudo pacman -Syu
```

Next, install Git by running:

```shell
$ sudo pacman -S git
```

To confirm that Git has been installed correctly, run the following command:

```shell
$ git --version
```

You should see output similar to:

```shell
Output
$ git version 2.34.1
```

# Set up Git

Configuration can be achieved by using the git config command.
Specifically, you need to provide your name and email address because Git embeds this information into each commit you do.
You can add this information by typing:

Now that we are done with installing Git, let us configure it for first time use using "git config" command.
We need to make sure your username and email address are set correctly. To set them, use the command:

```shell
$ git config --global user.name "Your Name"
$ git config --global user.email "youremail@domain.com"
```

You can display all the configuration items that have been set by entering the following command in your terminal:

```shell
$ git config --list
```

If all config field have been set up to your need the output should look something like

```shell
user.name=Your Name
user.email=youremail@domain.com
```

# Persist Git Credentials

By default, Git will prompt you to re-enter your username and password every time you interact with a remote repository. You can configure Git to cache or store your credentials to avoid this. Below are two common methods:

### 1. Credential Caching

Git can temporarily store your credentials in memory, so you don't need to re-enter them frequently. Run the following command to enable credential caching:

```shell
$ git config --global credential.helper cache
```

By default, credentials will be cached for 15 minutes. To adjust the timeout period (e.g., 1 hour), use:

```shell
$ git config --global credential.helper 'cache --timeout=3600'
```

---

### 2. Credential Storing

If you prefer to store your credentials permanently in plain text (less secure but convenient), you can use the following command:

```shell
$ git config --global credential.helper store
```

When using this method, your credentials will be saved in plain text in `~/.git-credentials`. Be cautious with this approach, especially on shared or public machines.

---

## Worked Exercise: Predicting and Verifying Git Configuration State

When configuring `user.name` and `user.email` after installing Git, beginners often wonder: *Does running `git config` modify existing commits, the Git index, or working tree files?*

### Exercise: Predict the State Transition

Consider an initialized Git repository with 3 commits:
- Commit A creates `notes.txt` (`"alpha\n"`)
- Commit B appends `"beta\n"`
- A branch `topic` is branched from Commit B
- Commit C on `main` adds `todo.txt` (`"one\n"`)

Now, suppose you execute:
```bash
git config user.name "Alice Contributor"
git config user.email "alice@example.org"
```

#### Questions to Predict:
1. **Ref / Commit Ancestry:** Does running `git config` alter the commit SHA of Commit C or the branch reference `refs/heads/main`?
2. **Index (Staging Area):** Does changing configuration stage any modifications in `git status`?
3. **Working Tree:** Are files `notes.txt` or `todo.txt` modified?
4. **Subsequent Commits:** When a new Commit D is created, which exact Git object records the updated identity?

---

### Executing and Explaining the Result

Let's verify the prediction against actual Git internals:

1. **Previous Commits and Refs Remain Frozen:**
   - Previous commit objects (A, B, C) are immutable cryptographic snapshots. Running `git config` does **not** rewrite existing commit objects or modify `refs/heads/main`.
2. **Index and Working Tree Are Untouched:**
   - Configuration values are written strictly to Git's configuration storage file (`.git/config` locally, or `~/.gitconfig` globally). The working tree and index remain 100% clean.
3. **Next Commit Records the Identity Object:**
   - When Commit D is created, Git formats the commit object header using the configured identity:
     ```text
     author Alice Contributor <alice@example.org> 1700000000 +0000
     committer Alice Contributor <alice@example.org> 1700000000 +0000
     ```
   - Running `git cat-file -p HEAD` directly inspects the commit object and proves the new author metadata is embedded into the newly generated commit SHA.

---

### Automated Verification

To run this prediction-and-verification exercise programmatically:

```bash
python3 work/R03-T030/check.py
```
