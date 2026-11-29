#!/usr/bin/env python3
"""
Automated verification script for Task R03-T030:
Prediction-and-verification exercise for installing and configuring Git.

Student: Krrish Raj (2601010426)
Task: R03-T030
Repository: https://github.com/s-and-ai-ru-4/first-contributions
Target Guide: docs/additional-material/git_workflow_scenarios/installing-git-arch.md
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def run_cmd(cmd, cwd, env=None, check=True):
    res = subprocess.run(
        cmd,
        cwd=cwd,
        env=env,
        check=check,
        capture_output=True,
        text=True,
    )
    return res


def main():
    base_dir = Path(__file__).resolve().parent
    evidence_file = base_dir / "evidence.json"
    results_file = base_dir / "results.txt"

    git_ver = run_cmd(["git", "--version"], cwd=base_dir).stdout.strip()
    python_ver = sys.version.replace("\n", " ")

    with tempfile.TemporaryDirectory() as tmpdir:
        repo_dir = Path(tmpdir) / "test_repo"
        repo_dir.mkdir()

        temp_global_config = Path(tmpdir) / "temp_global_gitconfig"
        temp_global_config.touch()

        env = os.environ.copy()
        # Remove any ambient author/committer overrides so git reads from config
        env.pop("GIT_AUTHOR_NAME", None)
        env.pop("GIT_AUTHOR_EMAIL", None)
        env.pop("GIT_COMMITTER_NAME", None)
        env.pop("GIT_COMMITTER_EMAIL", None)
        env["GIT_CONFIG_GLOBAL"] = str(temp_global_config)

        # Step 1: Initialize repository on branch main
        run_cmd(["git", "init", "-b", "main"], cwd=repo_dir, env=env)

        # Set initial author via local config
        run_cmd(["git", "config", "user.name", "Course Student"], cwd=repo_dir, env=env)
        run_cmd(["git", "config", "user.email", "student@example.invalid"], cwd=repo_dir, env=env)

        # Commit A: creates notes.txt with "alpha\n"
        notes_file = repo_dir / "notes.txt"
        notes_file.write_text("alpha\n")
        run_cmd(["git", "add", "notes.txt"], cwd=repo_dir, env=env)
        run_cmd(["git", "commit", "-m", "Commit A: creates notes.txt with alpha"], cwd=repo_dir, env=env)
        commit_a = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()

        # Commit B: appends "beta\n"
        with open(notes_file, "a") as f:
            f.write("beta\n")
        run_cmd(["git", "add", "notes.txt"], cwd=repo_dir, env=env)
        run_cmd(["git", "commit", "-m", "Commit B: appends beta"], cwd=repo_dir, env=env)
        commit_b = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()

        # Create branch topic at B
        run_cmd(["git", "branch", "topic"], cwd=repo_dir, env=env)

        # Commit C: adds todo.txt with "one\n" on main
        todo_file = repo_dir / "todo.txt"
        todo_file.write_text("one\n")
        run_cmd(["git", "add", "todo.txt"], cwd=repo_dir, env=env)
        run_cmd(["git", "commit", "-m", "Commit C: adds todo.txt with one"], cwd=repo_dir, env=env)
        commit_c_pre = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()
        tree_c_pre = run_cmd(["git", "rev-parse", "HEAD^{tree}"], cwd=repo_dir, env=env).stdout.strip()

        # Step 2: Exercise Execution - update user identity via git config
        new_author_name = "Alice Contributor"
        new_author_email = "alice@example.org"
        run_cmd(["git", "config", "user.name", new_author_name], cwd=repo_dir, env=env)
        run_cmd(["git", "config", "user.email", new_author_email], cwd=repo_dir, env=env)

        # Verify predictions on existing state
        commit_c_post = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()
        tree_c_post = run_cmd(["git", "rev-parse", "HEAD^{tree}"], cwd=repo_dir, env=env).stdout.strip()
        status_after_config = run_cmd(["git", "status", "--porcelain"], cwd=repo_dir, env=env).stdout.strip()

        # Step 3: Create Commit D and inspect object header
        profile_file = repo_dir / "profile.txt"
        profile_file.write_text("new contributor profile\n")
        run_cmd(["git", "add", "profile.txt"], cwd=repo_dir, env=env)
        run_cmd(["git", "commit", "-m", "Commit D: add profile under new identity"], cwd=repo_dir, env=env)
        commit_d = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()

        # Inspect raw commit object
        cat_file_out = run_cmd(["git", "cat-file", "-p", commit_d], cwd=repo_dir, env=env).stdout

        assertions = []

        # 1. Existing commit SHA and tree are immutable and unchanged by config
        fact1 = (commit_c_pre == commit_c_post and tree_c_pre == tree_c_post)
        assertions.append({
            "fact": "Existing commit hash and tree remain immutable after git config execution",
            "passed": fact1,
            "details": f"Pre SHA: {commit_c_pre}, Post SHA: {commit_c_post}"
        })
        assert fact1, "Assertion 1 failed: Prior commit modified by git config"

        # 2. Status remains clean (no uncommitted index or working tree changes)
        fact2 = (status_after_config == "")
        assertions.append({
            "fact": "Index and working tree remain completely clean after git config execution",
            "passed": fact2,
            "details": f"Status output length: {len(status_after_config)}"
        })
        assert fact2, "Assertion 2 failed: Working tree/index contaminated by config"

        # 3. New commit object explicitly embeds updated author identity
        fact3 = (f"author {new_author_name} <{new_author_email}>" in cat_file_out and
                 f"committer {new_author_name} <{new_author_email}>" in cat_file_out)
        assertions.append({
            "fact": "Subsequent commit object dynamically embeds the configured user identity",
            "passed": fact3,
            "details": f"Commit object header contains author '{new_author_name} <{new_author_email}>'"
        })
        assert fact3, "Assertion 3 failed: Commit D does not contain new author identity"

        # 4. Topic branch pointer unaffected at Commit B
        topic_ref = run_cmd(["git", "rev-parse", "refs/heads/topic"], cwd=repo_dir, env=env).stdout.strip()
        fact4 = (topic_ref == commit_b)
        assertions.append({
            "fact": "Topic branch remained untouched at Commit B",
            "passed": fact4,
            "details": f"Expected: {commit_b}, Actual: {topic_ref}"
        })
        assert fact4, "Assertion 4 failed: Topic branch pointer altered"

        evidence = {
            "task_id": "R03-T030",
            "student": {
                "name": "Krrish Raj",
                "enrollment": "2601010426",
                "section": "C",
                "lab": "Lab 2"
            },
            "tool_versions": {
                "git": git_ver,
                "python": python_ver
            },
            "exercise_verification": {
                "commit_a": commit_a,
                "commit_b": commit_b,
                "commit_c": commit_c_pre,
                "commit_d": commit_d,
                "configured_author": f"{new_author_name} <{new_author_email}>",
                "cat_file_header": cat_file_out.split("\n\n")[0]
            },
            "assertions": assertions,
            "status": "PASSED"
        }

        with open(evidence_file, "w") as f:
            json.dump(evidence, f, indent=2)

        results_lines = [
            "=== Task R03-T030 Verification Results ===",
            "Status: PASSED",
            f"Git Version: {git_ver}",
            f"Python Version: {python_ver}",
            "",
            "Assertions Verified:"
        ]
        for i, a in enumerate(assertions, 1):
            results_lines.append(f"[{'PASS' if a['passed'] else 'FAIL'}] Fact {i}: {a['fact']}")
            results_lines.append(f"  Details: {a['details']}")

        results_lines.append("\nIdentity & Object Header Verified:")
        results_lines.append(f"- Commit C Tip: {commit_c_pre[:8]} (Immutable)")
        results_lines.append(f"- Commit D Tip: {commit_d[:8]}")
        results_lines.append(f"- Embedded Author: {new_author_name} <{new_author_email}>")

        results_file.write_text("\n".join(results_lines) + "\n")
        print("\n".join(results_lines))
        return 0


if __name__ == "__main__":
    sys.exit(main())
