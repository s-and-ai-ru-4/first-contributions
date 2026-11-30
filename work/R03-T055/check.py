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


    git("config", "--local", "user.useConfigOnly", "true")
    git("config", "--local", "--unset", "user.email")
    write("todo.txt", "one\ntwo\n")
    git("add", "todo.txt")
    pending_tree = output("write-tree")
    failure = git("commit", "-m", "D: Update todo", check=False)
    assert failure.returncode != 0
    assert any(word in failure.stderr.lower() for word in ("email", "identity"))
    assert output("rev-parse", "refs/heads/main") == c
    assert output("write-tree") == pending_tree
    assert output("status", "--short") == "M  todo.txt"
    print(f"Observed missing-identity exit code: {failure.returncode}")

    git("config", "--local", "user.email", "student@example.invalid")
    git("commit", "-m", "D: Update todo")
    assert output("rev-parse", "HEAD^") == c
    assert output("rev-parse", "HEAD^{tree}") == pending_tree
    assert output("log", "-1", "--format=%an <%ae>") == "Course Student <student@example.invalid>"
    assert output("rev-parse", "refs/heads/topic") == b
    assert output("status", "--porcelain") == ""
    print("PASS: failed commit kept the index and refs intact.")
    print("PASS: setting only the local email committed the staged tree with the expected identity.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        run_check(Path(directory))
