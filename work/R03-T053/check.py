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


    git("switch", "topic")
    git("merge", "--ff-only", "main")
    c_tree = output("rev-parse", "HEAD^{tree}")
    git("reset", "--keep", "HEAD~1")
    assert output("rev-parse", "HEAD") == b
    recovery = output("log", "--all", "-1", "--format=%H", "--", "todo.txt")
    assert recovery == c
    assert output("log", "-1", "--format=%H", "--", "todo.txt") == ""
    assert not (repo / "todo.txt").exists()

    # Explicitly repair the local topic pointer without editing main.
    git("reset", "--keep", recovery)
    assert output("symbolic-ref", "HEAD") == "refs/heads/topic"
    assert output("rev-parse", "refs/heads/topic") == c
    assert output("rev-parse", "refs/heads/main") == c
    assert output("rev-parse", "HEAD^{tree}") == c_tree
    assert (repo / "todo.txt").read_text(encoding="utf-8") == "one\n"
    assert output("status", "--porcelain") == ""
    print("PASS: after resetting topic to B, log found C and topic recovered its exact tree.")
    print("PASS: todo.txt contains one line, main stayed fixed, and the worktree is clean.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        run_check(Path(directory))
