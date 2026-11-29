## Understanding .gitignore

The `.gitignore` file is an essential component of Git's workflow. It tells Git which files and folders to ignore, preventing unnecessary or sensitive data from being tracked in your repository.

## Why use .gitignore?

Certain files should not be included in version control because they are either:
- Temporary or system-generated (e.g., cache, build files, logs)
- Large dependencies that can be reinstalled (e.g., `node_modules`)
- Personal or sensitive configuration files (e.g., API keys, environment variables)
- IDE or editor-specific files (e.g., `.vscode/`, `.idea/`)

Ignoring these files keeps the repository clean, reduces conflicts, and prevents security risks.

## Creating a .gitignore File

To create a `.gitignore` file:
1. In your project root directory, create a new text file named `.gitignore`.
2. List the files and folders you want to ignore, one per line.
3. Save the file.

### Basic Syntax for .gitignore
- `*` → Wildcard for matching multiple files.
- `/` → Specifies a path relative to `.gitignore`.
- `#` → Adds comments.

### Example .gitignore File:
```sh
# Ignore Mac system files
.DS_Store

# Ignore dependency folders
node_modules/
venv/

# Ignore log and cache files
*.log
.cache/

# Ignore environment files
.env

# Ignore all text files
*.txt
```

## Global .gitignore (For All Projects)
To create a global `.gitignore` file (applies to all repositories):
```sh
git config --global core.excludesfile ~/.gitignore_global
```
Then edit `~/.gitignore_global` as you would edit a local `.gitignore` file.

## Removing Files from Git Tracking

If a file was already committed before adding it to `.gitignore`, you need to remove it from tracking:

- **Untrack a single file** (but keep it locally):
  ```sh
  git rm --cached filename
  ```

- **Untrack all ignored files**:
  ```sh
  git rm -r --cached .
  git add .
  git commit -m "Updated .gitignore"
  ```

To undo `git rm --cached filename`, use:
```sh
git add filename
```

---

## Precondition Checklist for Managing .gitignore

Before configuring `.gitignore` or modifying tracked index entries, ensure your repository satisfies the following preconditions:

| Prerequisite | Required State | How to Verify |
| :--- | :--- | :--- |
| **Active Git Repository** | Initialized repository with at least one commit | `git rev-parse --is-inside-work-tree` |
| **Current Branch** | Checked out on the branch where exclusion applies | `git branch --show-current` |
| **Clean Staged Changes** | No uncommitted merge or staging conflicts | `git status --porcelain` |
| **Tracked vs Untracked** | Be aware that `.gitignore` only excludes **untracked** files | `git ls-files <filename>` |
| **Local Config Isolation** | Global exclusions (`core.excludesfile`) configured without contaminating global settings | `git config --get core.excludesfile` |

### Minimal Setup & Untracking Workflow Example

Suppose a temporary log file `debug.log` was accidentally committed, and you want to ignore it along with future `.log` files:

1. **Verify the file is currently tracked by Git:**
   ```bash
   git ls-files debug.log
   ```
2. **Add the ignore pattern to `.gitignore`:**
   ```bash
   echo "*.log" >> .gitignore
   git add .gitignore
   ```
3. **Untrack the file from Git's index without deleting it locally:**
   ```bash
   git rm --cached debug.log
   ```
4. **Commit the changes:**
   ```bash
   git commit -m "chore: untrack debug.log and configure .gitignore"
   ```
5. **Verify that the file is preserved in your workspace but ignored by Git:**
   ```bash
   # File still exists on disk:
   ls -la debug.log
   # File is absent from Git tracking index:
   git ls-files debug.log
   # Working tree reports clean status:
   git status --porcelain
   ```

### Automated Verification

This precondition checklist and minimal setup workflow is verified in an isolated test environment:

```bash
python3 work/R03-T029/check.py
```

