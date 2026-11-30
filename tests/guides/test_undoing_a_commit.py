#!/usr/bin/env python3
"""Isolated integration test for docs/additional-material/git_workflow_scenarios/undoing-a-commit.md."""

from __future__ import annotations

import argparse
import os
import pathlib
import subprocess
import sys
import tempfile


def make_env() -> dict[str, str]:
    return {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"),
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_SYSTEM": "/dev/null",
        "LC_ALL": "C",
    }


def run_git(
    args: list[str],
    cwd: pathlib.Path,
    env: dict[str, str],
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        env=env,
        text=True,
        capture_output=True,
        check=True,
    )


def init_base_repo(repo: pathlib.Path, env: dict[str, str]) -> dict[str, str]:
    run_git(["init", "-b", "main"], repo, env)
    run_git(["config", "--local", "user.name", "Course Student"], repo, env)
    run_git(["config", "--local", "user.email", "student@example.invalid"], repo, env)

    # Commit A: create notes.txt with "alpha\n"
    (repo / "notes.txt").write_text("alpha\n", encoding="utf-8")
    run_git(["add", "notes.txt"], repo, env)
    run_git(["commit", "-m", "A: create notes.txt"], repo, env)
    oid_a = run_git(["rev-parse", "HEAD"], repo, env).stdout.strip()

    # Commit B: append "beta\n"
    (repo / "notes.txt").write_text("alpha\nbeta\n", encoding="utf-8")
    run_git(["add", "notes.txt"], repo, env)
    run_git(["commit", "-m", "B: append beta"], repo, env)
    oid_b = run_git(["rev-parse", "HEAD"], repo, env).stdout.strip()

    # Branch topic at B
    run_git(["branch", "topic", oid_b], repo, env)

    # Commit C: add todo.txt with "one\n"
    (repo / "todo.txt").write_text("one\n", encoding="utf-8")
    run_git(["add", "todo.txt"], repo, env)
    run_git(["commit", "-m", "C: add todo.txt"], repo, env)
    oid_c = run_git(["rev-parse", "HEAD"], repo, env).stdout.strip()

    return {"A": oid_a, "B": oid_b, "C": oid_c}


def test_unstage_single_file(omit_reset: bool = False) -> dict[str, object]:
    env = make_env()
    with tempfile.TemporaryDirectory(prefix="undoing-unstage-") as tmp:
        repo = pathlib.Path(tmp) / "repo"
        repo.mkdir()
        oids = init_base_repo(repo, env)

        # Modify both notes.txt and todo.txt, then stage all with `git add .`
        (repo / "notes.txt").write_text("alpha\nbeta\ngamma\n", encoding="utf-8")
        (repo / "todo.txt").write_text("one\ntwo\n", encoding="utf-8")
        run_git(["add", "."], repo, env)

        if not omit_reset:
            run_git(["reset", "todo.txt"], repo, env)

        staged = run_git(["diff", "--cached", "--name-only"], repo, env).stdout.splitlines()
        unstaged = run_git(["diff", "--name-only"], repo, env).stdout.splitlines()
        assert staged == ["notes.txt"], f"Expected only notes.txt staged after `git reset todo.txt`, got {staged}"
        assert unstaged == ["todo.txt"], f"Expected todo.txt unstaged with working-tree edits kept, got {unstaged}"

        # Commit notes.txt first, then stage and commit todo.txt separately
        run_git(["commit", "-m", "Changed notes.txt"], repo, env)
        oid_notes = run_git(["rev-parse", "HEAD"], repo, env).stdout.strip()
        assert oid_notes != oids["C"]
        assert run_git(["diff", "--name-only"], repo, env).stdout.splitlines() == ["todo.txt"]

        run_git(["add", "todo.txt"], repo, env)
        run_git(["commit", "-m", "Changed todo.txt"], repo, env)
        commit_count = int(run_git(["rev-list", "--count", "main"], repo, env).stdout.strip())
        assert commit_count == 5, f"Expected 5 commits after two separate commits, got {commit_count}"

        return {
            "base_c_oid": oids["C"],
            "notes_commit_oid": oid_notes,
            "final_commit_count": commit_count,
        }


def test_hard_reset_two_commits(omit_reset: bool = False) -> dict[str, object]:
    env = make_env()
    with tempfile.TemporaryDirectory(prefix="undoing-hard-") as tmp:
        repo = pathlib.Path(tmp) / "repo"
        repo.mkdir()
        oids = init_base_repo(repo, env)

        # Two experimental commits on top of C
        (repo / "crazy.php").write_text("<?php echo 'exp1';\n", encoding="utf-8")
        run_git(["add", "crazy.php"], repo, env)
        run_git(["commit", "-m", "Started a crazy dev"], repo, env)
        oid_exp1 = run_git(["rev-parse", "HEAD"], repo, env).stdout.strip()

        (repo / "crazy.php").write_text("<?php echo 'exp2';\n", encoding="utf-8")
        (repo / "notes.txt").write_text("alpha\nbeta\nscratch\n", encoding="utf-8")
        run_git(["add", "."], repo, env)
        run_git(["commit", "-m", "Continued dev"], repo, env)
        oid_exp2 = run_git(["rev-parse", "HEAD"], repo, env).stdout.strip()

        assert int(run_git(["rev-list", "--count", "main"], repo, env).stdout.strip()) == 5

        if not omit_reset:
            run_git(["reset", "--hard", "HEAD~2"], repo, env)

        head_after = run_git(["rev-parse", "HEAD"], repo, env).stdout.strip()
        assert head_after == oids["C"], f"Expected HEAD reset to C ({oids['C']}), got {head_after}"
        assert not (repo / "crazy.php").exists(), "Expected crazy.php to be removed by `git reset --hard HEAD~2`"
        assert (repo / "notes.txt").read_text(encoding="utf-8") == "alpha\nbeta\n"
        assert run_git(["status", "--porcelain"], repo, env).stdout.strip() == ""
        assert run_git(["rev-parse", "topic"], repo, env).stdout.strip() == oids["B"]

        return {
            "base_c_oid": oids["C"],
            "discarded_commits": [oid_exp1, oid_exp2],
            "head_after_reset": head_after,
            "topic_oid": oids["B"],
        }


def run_all(omit_reset: bool = False) -> dict[str, object]:
    res1 = test_unstage_single_file(omit_reset=omit_reset)
    res2 = test_hard_reset_two_commits(omit_reset=omit_reset)
    return {"unstage_single_file": res1, "hard_reset_two_commits": res2}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify undoing-a-commit guide workflow.")
    parser.add_argument(
        "--omit-reset",
        action="store_true",
        help="Deliberately omit the decisive git reset commands (expected to fail).",
    )
    args = parser.parse_args(argv)
    run_all(omit_reset=args.omit_reset)
    print("test_undoing_a_commit: all assertions passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
