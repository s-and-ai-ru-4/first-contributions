import json
import subprocess
import tempfile
from pathlib import Path

OUT = Path(__file__).resolve().parent
IDENT = ["-c", "user.name=Course Student", "-c", "user.email=student@example.invalid"]


def run(repo, *args, check=True):
    return subprocess.run(["git", *IDENT, *args], cwd=repo,
                          capture_output=True, text=True, check=check)


def git(repo, *args):
    return run(repo, *args).stdout.strip()


with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)
    git(repo, "init", "-b", "main")

    (repo / "notes.txt").write_text("alpha\n")
    git(repo, "add", "notes.txt")
    git(repo, "commit", "-m", "A")
    A = git(repo, "rev-parse", "HEAD")

    with open(repo / "notes.txt", "a") as f:
        f.write("beta\n")
    git(repo, "add", "notes.txt")
    git(repo, "commit", "-m", "B")
    B = git(repo, "rev-parse", "HEAD")
    git(repo, "branch", "topic")

    (repo / "todo.txt").write_text("one\n")
    git(repo, "add", "todo.txt")
    git(repo, "commit", "-m", "C")
    C = git(repo, "rev-parse", "HEAD")

    # PREDICTION (made before running the reset)
    expected = {
        "main_ref": B,
        "index_tree": git(repo, "rev-parse", f"{B}^{{tree}}"),
        "worktree_files": {"notes.txt": "alpha\nbeta\n"},
        "orig_head": C,
    }

    # The guide's literal two-argument form is not valid git
    bad = run(repo, "reset", "topic", "main", "--hard", check=False)
    assert bad.returncode != 0, "guide's two-argument form should fail"
    assert git(repo, "rev-parse", "main") == C, "failed reset must not move main"

    # The real operation: reset main to topic
    good = run(repo, "reset", "--hard", "topic", check=False)
    assert good.returncode == 0, good.stderr

    actual = {
        "main_ref": git(repo, "rev-parse", "main"),
        "index_tree": git(repo, "write-tree"),
        "worktree_files": {
            p.name: p.read_text() for p in sorted(repo.iterdir()) if p.is_file()
        },
        "orig_head": git(repo, "rev-parse", "ORIG_HEAD"),
    }
    status = git(repo, "status", "--porcelain")

    assert actual["main_ref"] == expected["main_ref"], "main should now point at B"
    assert actual["index_tree"] == expected["index_tree"], "index should match B's tree"
    assert actual["worktree_files"] == expected["worktree_files"], "todo.txt should be gone"
    assert actual["orig_head"] == expected["orig_head"], "ORIG_HEAD should keep C"
    assert status == "", "worktree and index should be clean"
    assert git(repo, "cat-file", "-t", C) == "commit", "C must still exist"

    result = {
        "git_version": git(repo, "--version"),
        "inputs": {"commit_ids": {"A": A, "B": B, "C": C},
                   "command": "git reset --hard topic (on main)"},
        "expected": expected,
        "actual": actual,
    }

(OUT / "results.json").write_text(json.dumps(result, indent=2))
print("All checks passed.")
print(json.dumps(result, indent=2))
