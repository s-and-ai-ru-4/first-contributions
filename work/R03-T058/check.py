import json
import subprocess
import tempfile
from pathlib import Path

OUT = Path(__file__).resolve().parent

LOCAL_CONFIG = {
    "user.name": "Course Student",
    "user.email": "student@example.invalid",
    "merge.conflictStyle": "merge",
    "commit.gpgsign": "false",
}


def run(repo, *args, check=True):
    return subprocess.run(["git", *args], cwd=repo,
                          capture_output=True, text=True, check=check)


def git(repo, *args):
    return run(repo, *args).stdout.strip()


def global_config():
    r = subprocess.run(["git", "config", "--global", "--list"],
                       capture_output=True, text=True)
    return r.stdout


global_before = global_config()

with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)
    git(repo, "init", "-b", "main")
    for key, value in LOCAL_CONFIG.items():
        git(repo, "config", "--local", key, value)

    # Commit A
    (repo / "notes.txt").write_text("alpha\n")
    git(repo, "add", "notes.txt")
    git(repo, "commit", "-m", "A")
    A = git(repo, "rev-parse", "HEAD")

    # Commit B
    (repo / "notes.txt").write_text("alpha\nbeta\n")
    git(repo, "add", "notes.txt")
    git(repo, "commit", "-m", "B")
    B = git(repo, "rev-parse", "HEAD")
    git(repo, "branch", "topic")

    # Commit C
    (repo / "todo.txt").write_text("one\n")
    git(repo, "add", "todo.txt")
    git(repo, "commit", "-m", "C")
    C = git(repo, "rev-parse", "HEAD")

    # Make the conflict: topic and main both change line 2 of notes.txt
    git(repo, "switch", "topic")
    (repo / "notes.txt").write_text("alpha\nbeta-topic\n")
    git(repo, "add", "notes.txt")
    git(repo, "commit", "-m", "D (topic edits notes.txt)")
    D = git(repo, "rev-parse", "HEAD")

    git(repo, "switch", "main")
    (repo / "notes.txt").write_text("alpha\nbeta-main\n")
    git(repo, "add", "notes.txt")
    git(repo, "commit", "-m", "E (main edits notes.txt)")
    E = git(repo, "rev-parse", "HEAD")

    # PREREQUISITES made visible and asserted
    assert git(repo, "rev-parse", "--abbrev-ref", "HEAD") == "main", "must be on main"
    assert git(repo, "status", "--porcelain") == "", "worktree must be clean before merge"
    assert git(repo, "diff", "--cached", "--name-only") == "", "nothing may be staged"
    assert git(repo, "rev-parse", "topic") == D, "topic must be the branch to merge"
    for key, value in LOCAL_CONFIG.items():
        assert git(repo, "config", "--local", key) == value, f"local config {key} missing"
    assert git(repo, "config", "--show-origin", "user.email").startswith("file:"), \
        "identity must come from a config file"

    # git status | git merge creates the conflict
    merge = run(repo, "merge", "topic", check=False)
    assert merge.returncode != 0, "merge should stop with a conflict"
    assert git(repo, "rev-parse", "-q", "--verify", "MERGE_HEAD") == D, "merge must be in progress"
    status_conflict = git(repo, "status", "--porcelain")
    assert status_conflict == "UU notes.txt", f"unexpected status: {status_conflict!r}"
    assert git(repo, "diff", "--name-only", "--diff-filter=U") == "notes.txt"

    conflicted = (repo / "notes.txt").read_text()
    assert "<<<<<<< HEAD" in conflicted, "missing <<<<<<< marker"
    assert "=======" in conflicted, "missing ======= marker"
    assert ">>>>>>> topic" in conflicted, "missing >>>>>>> marker"

    # Resolve by combining both changes, then git add
    resolved_text = "alpha\nbeta-main\nbeta-topic\n"
    (repo / "notes.txt").write_text(resolved_text)
    git(repo, "add", "notes.txt")
    assert git(repo, "diff", "--name-only", "--diff-filter=U") == "", "no unmerged paths should remain"
    assert git(repo, "diff", "--cached", "--name-only") == "notes.txt", "notes.txt must be staged"

    # git commit -m "Resolved merge conflicts"
    commit = run(repo, "commit", "-m", "Resolved merge conflicts", check=False)
    assert commit.returncode == 0, commit.stderr

    head = git(repo, "rev-parse", "HEAD")
    parents = git(repo, "rev-list", "--parents", "-n", "1", "HEAD").split()[1:]
    assert parents == [E, D], "merge commit must have parents E and D"
    assert git(repo, "log", "-1", "--format=%s") == "Resolved merge conflicts"
    assert git(repo, "log", "-1", "--format=%ae") == "student@example.invalid"
    assert (repo / "notes.txt").read_text() == resolved_text
    assert "<<<<<<<" not in (repo / "notes.txt").read_text(), "markers must be removed"
    assert (repo / "todo.txt").read_text() == "one\n", "todo.txt must survive the merge"
    assert git(repo, "status", "--porcelain") == "", "worktree must be clean afterwards"
    assert run(repo, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False).returncode != 0, \
        "MERGE_HEAD must be gone"

    result = {
        "git_version": git(repo, "--version"),
        "inputs": {
            "commit_ids": {"A": A, "B": B, "C": C, "D": D, "E": E},
            "local_config": LOCAL_CONFIG,
            "commands": ["git status", "git add notes.txt",
                         'git commit -m "Resolved merge conflicts"'],
        },
        "expected": {
            "conflict_status": "UU notes.txt",
            "merge_commit_parents": [E, D],
            "final_notes_txt": resolved_text,
        },
        "actual": {
            "conflict_status": status_conflict,
            "merge_commit_parents": parents,
            "merge_commit": head,
            "final_notes_txt": (repo / "notes.txt").read_text(),
        },
    }

assert global_config() == global_before, "global git config was modified"
result["global_config_untouched"] = True

(OUT / "results.json").write_text(json.dumps(result, indent=2))
print("All checks passed.")
print(json.dumps(result, indent=2))
