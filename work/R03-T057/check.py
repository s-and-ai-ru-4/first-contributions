import json
import subprocess
import tempfile
from pathlib import Path

OUT = Path(__file__).resolve().parent
IDENT = ["-c", "user.name=Course Student", "-c", "user.email=student@example.invalid"]


def git(repo, *args):
    r = subprocess.run(["git", *IDENT, *args], cwd=repo,
                       capture_output=True, text=True, check=True)
    return r.stdout.strip()


def lines(text):
    return [l for l in text.splitlines() if l]


with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)
    git(repo, "init", "-b", "main")

    # Commit A: notes.txt with "alpha\n"
    (repo / "notes.txt").write_text("alpha\n")
    git(repo, "add", "notes.txt")
    git(repo, "commit", "-m", "A")
    A = git(repo, "rev-parse", "HEAD")

    # Commit B: append "beta\n"
    with open(repo / "notes.txt", "a") as f:
        f.write("beta\n")
    git(repo, "add", "notes.txt")
    git(repo, "commit", "-m", "B")
    B = git(repo, "rev-parse", "HEAD")

    # Branch topic at B
    git(repo, "branch", "topic")

    # Commit C: todo.txt with "one\n"
    (repo / "todo.txt").write_text("one\n")
    git(repo, "add", "todo.txt")
    git(repo, "commit", "-m", "C")
    C = git(repo, "rev-parse", "HEAD")

    # The two commands being compared (both are git log)
    plain = lines(git(repo, "log", "--format=%H", "main"))
    excl = lines(git(repo, "log", "--format=%H", "main", "^topic"))
    authors = set(lines(git(repo, "log", "--format=%an <%ae>", "main")))
    topic_tip = git(repo, "rev-parse", "topic")

    # Assertions
    assert topic_tip == B, "topic should point at commit B"
    assert plain == [C, B, A], "git log main should list C, B, A"
    assert excl == [C], "git log main ^topic should list only C"
    assert B not in excl and A not in excl, "B and A must be excluded"
    assert authors == {"Course Student <student@example.invalid>"}, "wrong author"

    result = {
        "git_version": git(repo, "--version"),
        "inputs": {"commands": ["git log main", "git log main ^topic"]},
        "expected": {"plain": [C, B, A], "excluded": [C]},
        "actual": {"plain": plain, "excluded": excl},
    }

(OUT / "results.json").write_text(json.dumps(result, indent=2))
print("All checks passed.")
print(json.dumps(result, indent=2))
