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
    assert output("rev-parse", "topic~1") == a
    assert output("rev-list", "--count", "refs/heads/topic") == "2"
    assert output("rev-list", "--count", "refs/heads/main") == "3"
    before_tree = output("rev-parse", "HEAD^{tree}")

    # Use the same two-line todo edit as the guide without opening an editor.
    editor = root / "sequence_editor.py"
    editor.write_text(
        "from pathlib import Path\n"
        "import sys\n"
        "path = Path(sys.argv[1])\n"
        "lines = path.read_text().splitlines(keepends=True)\n"
        "picks = [i for i, line in enumerate(lines) if line.startswith('pick ')]\n"
        "assert len(picks) == 2\n"
        "lines[picks[1]] = lines[picks[1]].replace('pick ', 'squash ', 1)\n"
        "path.write_text(''.join(lines))\n",
        encoding="utf-8",
    )
    env["GIT_SEQUENCE_EDITOR"] = shlex.join([sys.executable, str(editor)])
    env["GIT_EDITOR"] = "true"
    git("rebase", "-i", "--root")

    assert output("symbolic-ref", "HEAD") == "refs/heads/topic"
    assert output("rev-parse", "refs/heads/topic") != b
    assert output("rev-list", "--count", "refs/heads/topic") == "1"
    assert output("rev-parse", "HEAD^{tree}") == before_tree
    assert output("rev-parse", "refs/heads/main") == c
    assert output("for-each-ref", "--format=%(refname)", "refs/remotes") == ""
    assert output("status", "--porcelain") == ""
    print("PASS: topic has one commit with the same tree. Main is unchanged.")
    print("PASS: HEAD points to topic, no remote refs exist, and the worktree is clean.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        run_check(Path(directory))
