#!/usr/bin/env python3
"""
Automated verification script for Task R03-T026:
Compare two ways to reach the state: gitflow develop branch initialization.

Student: Mantramurthy Kowshik (2601010428)
Task: R03-T026
Repository: https://github.com/s-and-ai-ru-4/first-contributions
Target Guide: docs/additional-material/git_workflow_scenarios/gitflow.md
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


def setup_fixture(repo_dir, remote_url, env):
    repo_dir.mkdir(parents=True, exist_ok=True)
    run_cmd(["git", "init", "-b", "main"], cwd=repo_dir, env=env)
    run_cmd(["git", "remote", "add", "origin", remote_url], cwd=repo_dir, env=env)

    # Commit A: creates notes.txt with "alpha\n"
    notes_file = repo_dir / "notes.txt"
    with open(notes_file, "w", encoding="utf-8") as f:
        f.write("alpha\n")
    run_cmd(["git", "add", "notes.txt"], cwd=repo_dir, env=env)
    run_cmd(["git", "commit", "-m", "Commit A: create notes.txt"], cwd=repo_dir, env=env)
    commit_a = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()

    # Commit B: appends "beta\n"
    with open(notes_file, "a", encoding="utf-8") as f:
        f.write("beta\n")
    run_cmd(["git", "add", "notes.txt"], cwd=repo_dir, env=env)
    run_cmd(["git", "commit", "-m", "Commit B: append beta"], cwd=repo_dir, env=env)
    commit_b = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()

    # Create branch topic at B
    run_cmd(["git", "branch", "topic"], cwd=repo_dir, env=env)

    # Commit C: adds todo.txt with "one\n"
    todo_file = repo_dir / "todo.txt"
    with open(todo_file, "w", encoding="utf-8") as f:
        f.write("one\n")
    run_cmd(["git", "add", "todo.txt"], cwd=repo_dir, env=env)
    run_cmd(["git", "commit", "-m", "Commit C: add todo.txt"], cwd=repo_dir, env=env)
    commit_c = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()

    run_cmd(["git", "push", "origin", "main"], cwd=repo_dir, env=env)

    return {
        "commit_a": commit_a,
        "commit_b": commit_b,
        "commit_c": commit_c
    }


def main():
    base_dir = Path(__file__).resolve().parent
    evidence_file = base_dir / "evidence.json"
    results_file = base_dir / "results.txt"

    with tempfile.TemporaryDirectory() as temp_root:
        remote_repo = Path(temp_root) / "remote.git"
        remote_repo.mkdir()
        run_cmd(["git", "init", "--bare", str(remote_repo)], cwd=temp_root)
        remote_url = f"file://{remote_repo.resolve()}"

        env = os.environ.copy()
        env["GIT_AUTHOR_NAME"] = "Course Student"
        env["GIT_AUTHOR_EMAIL"] = "student@example.invalid"
        env["GIT_COMMITTER_NAME"] = "Course Student"
        env["GIT_COMMITTER_EMAIL"] = "student@example.invalid"

        git_ver = run_cmd(["git", "--version"], cwd=temp_root).stdout.strip()
        python_ver = sys.version.replace("\n", " ")

        # Workflow 1: Guide's operation (git branch develop && git push -u origin develop)
        repo1 = Path(temp_root) / "repo1"
        f1 = setup_fixture(repo1, remote_url, env)

        # Execute Workflow 1 commands
        run_cmd(["git", "branch", "develop"], cwd=repo1, env=env)
        head_w1 = run_cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=repo1, env=env).stdout.strip()
        run_cmd(["git", "push", "-u", "origin", "develop"], cwd=repo1, env=env)
        upstream_w1 = run_cmd(["git", "rev-parse", "--abbrev-ref", "develop@{upstream}"], cwd=repo1, env=env).stdout.strip()
        config_remote_w1 = run_cmd(["git", "config", "branch.develop.remote"], cwd=repo1, env=env).stdout.strip()

        # Workflow 2: Alternative operation (git checkout -b develop && git push origin develop)
        repo2 = Path(temp_root) / "repo2"
        f2 = setup_fixture(repo2, remote_url, env)

        # Execute Workflow 2 commands
        run_cmd(["git", "checkout", "-b", "develop"], cwd=repo2, env=env)
        head_w2 = run_cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=repo2, env=env).stdout.strip()
        run_cmd(["git", "push", "origin", "develop"], cwd=repo2, env=env)
        upstream_check_w2 = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "develop@{upstream}"],
            cwd=repo2,
            env=env,
            capture_output=True,
            text=True
        )
        has_upstream_w2 = (upstream_check_w2.returncode == 0)

        # Check topic branch in both
        topic_commit_w1 = run_cmd(["git", "rev-parse", "refs/heads/topic"], cwd=repo1, env=env).stdout.strip()
        topic_commit_w2 = run_cmd(["git", "rev-parse", "refs/heads/topic"], cwd=repo2, env=env).stdout.strip()

        # Check develop ref commit in both
        dev_commit_w1 = run_cmd(["git", "rev-parse", "refs/heads/develop"], cwd=repo1, env=env).stdout.strip()
        dev_commit_w2 = run_cmd(["git", "rev-parse", "refs/heads/develop"], cwd=repo2, env=env).stdout.strip()

        assertions = [
            {
                "fact": "Both workflows start from equivalent fixtures with matching commit hashes",
                "passed": f1["commit_a"] == f2["commit_a"] and f1["commit_b"] == f2["commit_b"] and f1["commit_c"] == f2["commit_c"],
                "details": f"Commit C hash: {f1['commit_c']}"
            },
            {
                "fact": "Observable difference in working tree HEAD: git branch leaves HEAD on main, git checkout -b switches HEAD to develop",
                "passed": head_w1 == "main" and head_w2 == "develop",
                "details": f"Workflow 1 HEAD: {head_w1}, Workflow 2 HEAD: {head_w2}"
            },
            {
                "fact": "Observable difference in upstream tracking: git push -u sets branch.develop.remote, git push without -u does not",
                "passed": upstream_w1 == "origin/develop" and config_remote_w1 == "origin" and not has_upstream_w2,
                "details": f"Workflow 1 upstream: {upstream_w1}, Workflow 2 upstream exit code: {upstream_check_w2.returncode}"
            },
            {
                "fact": "Both workflows successfully created refs/heads/develop pointing to Commit C",
                "passed": dev_commit_w1 == f1["commit_c"] and dev_commit_w2 == f2["commit_c"],
                "details": f"Workflow 1 develop: {dev_commit_w1}, Workflow 2 develop: {dev_commit_w2}"
            },
            {
                "fact": "Topic branch remained untouched at Commit B in both workflows",
                "passed": topic_commit_w1 == f1["commit_b"] and topic_commit_w2 == f2["commit_b"],
                "details": f"Topic commit: {topic_commit_w1}"
            }
        ]

        all_passed = all(a["passed"] for a in assertions)

        evidence_data = {
            "task_id": "R03-T026",
            "student": {
                "name": "Mantramurthy Kowshik",
                "enrollment": "2601010428",
                "section": "A",
                "lab": "Lab 1"
            },
            "tool_versions": {
                "git": git_ver,
                "python": python_ver
            },
            "inputs": {
                "commit_a_hash": f1["commit_a"],
                "commit_b_hash": f1["commit_b"],
                "commit_c_hash": f1["commit_c"],
                "workflow_1": {
                    "commands": ["git branch develop", "git push -u origin develop"],
                    "active_head": head_w1,
                    "upstream": upstream_w1,
                    "config_remote": config_remote_w1
                },
                "workflow_2": {
                    "commands": ["git checkout -b develop", "git push origin develop"],
                    "active_head": head_w2,
                    "has_upstream": has_upstream_w2
                }
            },
            "assertions": assertions,
            "overall_status": "PASSED" if all_passed else "FAILED"
        }

        with open(evidence_file, "w", encoding="utf-8") as ef:
            json.dump(evidence_data, ef, indent=2)

        results_text = [
            "=== Test Results for Task R03-T026 ===",
            "Student: Mantramurthy Kowshik (2601010428)",
            f"Git Version: {git_ver}",
            f"Python Version: {python_ver}",
            f"Commit A: {f1['commit_a']}",
            f"Commit B: {f1['commit_b']}",
            f"Commit C: {f1['commit_c']}",
            f"Workflow 1 HEAD: {head_w1} (upstream: {upstream_w1})",
            f"Workflow 2 HEAD: {head_w2} (has upstream: {has_upstream_w2})",
            "",
            "Assertions:"
        ]
        for idx, a in enumerate(assertions, 1):
            results_text.append(f"  [{'PASS' if a['passed'] else 'FAIL'}] #{idx}: {a['fact']}")
            results_text.append(f"         Details: {a['details']}")

        results_text.append("")
        results_text.append(f"OVERALL: {'PASSED' if all_passed else 'FAILED'}")
        results_text.append("")

        with open(results_file, "w", encoding="utf-8") as rf:
            rf.write("\n".join(results_text))

        print("\n".join(results_text))
        if not all_passed:
            sys.exit(1)


if __name__ == "__main__":
    main()
