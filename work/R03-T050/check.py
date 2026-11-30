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
    write("notes.txt", "alpha\nbeta\nstaged\n")
    git("add", "notes.txt")
    write("notes.txt", "alpha\nbeta\nstaged\nunstaged\n")

    def state():
        return (
            output("symbolic-ref", "HEAD"),
            output("rev-parse", "refs/heads/main", "refs/heads/topic"),
            output("rev-list", "--parents", "--all"),
            output("write-tree"),
            output("show", ":notes.txt"),
            (repo / "notes.txt").read_text(encoding="utf-8"),
            output("status", "--porcelain"),
        )

    before = state()
    assert before[0] == "refs/heads/topic"
    assert before[1].splitlines() == [c, b]
    assert before[-1] == "MM notes.txt"
    assert before[4] == "alpha\nbeta\nstaged"
    assert before[5] == "alpha\nbeta\nstaged\nunstaged\n"
    assert git("config", "--global", "--get", "user.name", check=False).returncode == 1
    assert output("--version").startswith("git version ")
    git("config", "--global", "user.name", "Course Student")
    git("config", "--global", "user.email", "student@example.invalid")
    assert output("config", "--global", "--get", "user.name") == "Course Student"
    assert output("config", "--global", "--get", "user.email") == "student@example.invalid"
    assert state() == before
    print("PASS: the isolated global configuration gained name and email.")
    print("PASS: HEAD, refs, ancestry, index, working copy and MM status stayed identical.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        run_check(Path(directory))
