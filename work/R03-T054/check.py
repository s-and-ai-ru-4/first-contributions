import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile


def run_check(root):
    repo = root / "repository"
    repo.mkdir()
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(
        GIT_CONFIG_GLOBAL=str(root / "gitconfig"),
        GIT_CONFIG_NOSYSTEM="1",
        LC_ALL="C",
    )

    def git(*args, check=True):
        return subprocess.run(
            ["git", *args], cwd=repo, env=env, text=True,
            capture_output=True, check=check,
        )

    def output(*args):
        return git(*args).stdout.strip()

    def write(path, content):
        (repo / path).write_text(content, encoding="utf-8")

    git("init", "--initial-branch=main")
    git("config", "user.name", "Course Student")
    git("config", "user.email", "student@example.invalid")
    write("notes.txt", "alpha\n")
    git("add", "notes.txt")
    git("commit", "-m", "A: Create notes")
    a = output("rev-parse", "HEAD")
    write("notes.txt", "alpha\nbeta\n")
    git("add", "notes.txt")
    git("commit", "-m", "B: Append to notes")
    b = output("rev-parse", "HEAD")
    write("todo.txt", "one\n")
    git("add", "todo.txt")
    git("commit", "-m", "C: Add todo")
    c = output("rev-parse", "HEAD")
    git("branch", "topic", b)

    print(f"Python {sys.version.split()[0]}")
    print(output("--version"))
    print("Input: main contains A, B, C; topic points at B.")


    (repo / "sample data").mkdir()
    write("release notes.txt", "Release 1\n")
    write("sample data/example.txt", "Example\n")
    write("draft.txt", "Keep out of the amended commit\n")
    git("add", "--", "release notes.txt", "sample data")
    expected_paths = ["release notes.txt", "sample data/example.txt"]
    assert output("diff", "--cached", "--name-only").splitlines() == expected_paths
    git("commit", "--amend", "--no-edit")

    assert output("rev-parse", "HEAD") != c
    assert output("rev-parse", "HEAD^") == b
    assert output("rev-parse", "refs/heads/topic") == b
    assert output("diff-tree", "--no-commit-id", "--name-only", "-r", c, "HEAD").splitlines() == expected_paths
    assert output("show", "HEAD:release notes.txt") == "Release 1"
    assert output("show", "HEAD:sample data/example.txt") == "Example"
    assert output("status", "--short") == "?? draft.txt"
    print("PASS: amendment keeps the parent and adds exactly the staged paths.")
    print("PASS: both spaced paths retain their contents and draft.txt remains untracked.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        run_check(Path(directory))
