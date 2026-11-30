import json
import os
import subprocess
import tempfile
from pathlib import Path

OUT = Path(__file__).resolve().parent
NAME = "Course Student"
EMAIL = "student@example.invalid"


def real_global_config():
    r = subprocess.run(["git", "config", "--global", "--list"],
                       capture_output=True, text=True)
    return (r.returncode, r.stdout)


def git(env, cwd, *args, check=True):
    r = subprocess.run(["git", *args], cwd=cwd, env=env,
                       capture_output=True, text=True)
    if check and r.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {r.stderr}")
    return r


def out(env, cwd, *args):
    return git(env, cwd, *args).stdout.strip()


def setup():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        home = tmp / "home"
        repo = tmp / "repo"
        home.mkdir()
        repo.mkdir()

        # Isolated environment: the "global" config is a file inside this temp dir
        env = os.environ.copy()
        for k in list(env):
            if k.startswith("GIT_"):
                del env[k]
        env["HOME"] = str(home)
        env["GIT_CONFIG_GLOBAL"] = str(home / ".gitconfig")
        env["GIT_CONFIG_NOSYSTEM"] = "1"

        def commit(msg, n):
            e = dict(env)
            d = f"2026-01-01 00:00:0{n} +0000"
            e["GIT_AUTHOR_DATE"] = d
            e["GIT_COMMITTER_DATE"] = d
            git(e, repo, "commit", "-m", msg)
            return out(env, repo, "rev-parse", "HEAD")

        # Guide command 1: git --version
        version = out(env, repo, "--version")
        assert version.startswith("git version "), version

        # Prerequisite: no global config exists yet
        assert not (home / ".gitconfig").exists(), "global config must start empty"

        # Guide command 2: git config --global user.name / user.email
        git(env, repo, "config", "--global", "user.name", NAME)
        git(env, repo, "config", "--global", "user.email", EMAIL)

        # Guide command 3: git config --list (global part)
        listing = out(env, repo, "config", "--global", "--list").splitlines()
        assert listing == [f"user.name={NAME}", f"user.email={EMAIL}"], listing

        # Build the repository
        git(env, repo, "init", "-b", "main")
        assert git(env, repo, "config", "--local", "--get", "user.name",
                   check=False).returncode == 1, "no local identity should exist"
        origin = out(env, repo, "config", "--show-origin", "user.email")
        assert origin.startswith("file:") and ".gitconfig" in origin, origin

        (repo / "notes.txt").write_text("alpha\n")
        git(env, repo, "add", "notes.txt")
        A = commit("A", 0)

        with open(repo / "notes.txt", "a") as f:
            f.write("beta\n")
        git(env, repo, "add", "notes.txt")
        B = commit("B", 1)
        git(env, repo, "branch", "topic")

        (repo / "todo.txt").write_text("one\n")
        git(env, repo, "add", "todo.txt")
        C = commit("C", 2)

        state = {
            "version": version,
            "global_listing": listing,
            "commit_ids": {"A": A, "B": B, "C": C},
            "head_branch": out(env, repo, "rev-parse", "--abbrev-ref", "HEAD"),
            "refs": out(env, repo, "for-each-ref",
                        "--format=%(refname) %(objectname)").splitlines(),
            "log_main": out(env, repo, "log", "--format=%H", "main").splitlines(),
            "authors": sorted(set(out(env, repo, "log", "--all",
                                      "--format=%an <%ae> | %cn <%ce>").splitlines())),
            "tree": out(env, repo, "rev-parse", "HEAD^{tree}"),
            "index": out(env, repo, "ls-files", "-s").splitlines(),
            "files": {p.name: p.read_text()
                      for p in sorted(repo.iterdir()) if p.is_file()},
            "status": out(env, repo, "status", "--porcelain"),
        }
        return state


global_before = real_global_config()

run1 = setup()
run2 = setup()

A, B, C = (run1["commit_ids"][k] for k in "ABC")

expected = {
    "global_listing": [f"user.name={NAME}", f"user.email={EMAIL}"],
    "head_branch": "main",
    "refs": sorted([f"refs/heads/main {C}", f"refs/heads/topic {B}"]),
    "log_main": [C, B, A],
    "authors": [f"{NAME} <{EMAIL}> | {NAME} <{EMAIL}>"],
    "files": {"notes.txt": "alpha\nbeta\n", "todo.txt": "one\n"},
    "status": "",
}

actual = {k: run1[k] for k in expected}

for key in expected:
    assert actual[key] == expected[key], f"{key}: {actual[key]!r} != {expected[key]!r}"
assert len(run1["index"]) == 2, "index should hold exactly notes.txt and todo.txt"
assert run1["index"][0].endswith("notes.txt") and run1["index"][1].endswith("todo.txt")

# Reproducibility: second run in a separate temp dir matches the first
assert run1 == run2, "two runs in separate temporary directories differ"

# The real global git config was never touched
assert real_global_config() == global_before, "real global git config changed"

result = {
    "git_version": run1["version"],
    "inputs": {
        "commands": ["git --version",
                     'git config --global user.name "Course Student"',
                     'git config --global user.email "student@example.invalid"',
                     "git config --global --list"],
        "commit_ids": run1["commit_ids"],
        "isolation": "GIT_CONFIG_GLOBAL and HOME point into a temporary directory",
    },
    "expected": expected,
    "actual": actual,
    "index": run1["index"],
    "tree": run1["tree"],
    "two_runs_identical": True,
    "real_global_config_untouched": True,
}

(OUT / "results.json").write_text(json.dumps(result, indent=2))
print("All checks passed.")
print(json.dumps(result, indent=2))
