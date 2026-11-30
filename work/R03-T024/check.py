#!/usr/bin/env python3
"""
Automated verification script for Task R03-T024:
Clarify branch and remote behavior: removing branch from your repository.

Student: Mantramurthy Kowshik (2601010428)
Task: R03-T024
Repository: https://github.com/s-and-ai-ru-4/first-contributions
Target Guide: docs/additional-material/git_workflow_scenarios/removing-branch-from-your-repository.md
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

    with tempfile.TemporaryDirectory() as temp_root:
        local_repo = Path(temp_root) / "local"
        remote_repo = Path(temp_root) / "remote.git"

        # Initialize bare remote repo using file:// protocol
        remote_repo.mkdir()
        run_cmd(["git", "init", "--bare", str(remote_repo)], cwd=temp_root)
        remote_url = f"file://{remote_repo.resolve()}"

        # Initialize local repo
        local_repo.mkdir()
        env = os.environ.copy()
        env["GIT_AUTHOR_NAME"] = "Course Student"
        env["GIT_AUTHOR_EMAIL"] = "student@example.invalid"
        env["GIT_COMMITTER_NAME"] = "Course Student"
        env["GIT_COMMITTER_EMAIL"] = "student@example.invalid"

        git_ver = run_cmd(["git", "--version"], cwd=local_repo).stdout.strip()
        python_ver = sys.version.replace("\n", " ")

        run_cmd(["git", "init", "-b", "main"], cwd=local_repo, env=env)
        run_cmd(["git", "remote", "add", "origin", remote_url], cwd=local_repo, env=env)

        # Commit A: creates notes.txt with "alpha\n"
        notes_file = local_repo / "notes.txt"
        with open(notes_file, "w", encoding="utf-8") as f:
            f.write("alpha\n")
        run_cmd(["git", "add", "notes.txt"], cwd=local_repo, env=env)
        run_cmd(["git", "commit", "-m", "Commit A: create notes.txt"], cwd=local_repo, env=env)
        commit_a = run_cmd(["git", "rev-parse", "HEAD"], cwd=local_repo, env=env).stdout.strip()

        # Commit B: appends "beta\n"
        with open(notes_file, "a", encoding="utf-8") as f:
            f.write("beta\n")
        run_cmd(["git", "add", "notes.txt"], cwd=local_repo, env=env)
        run_cmd(["git", "commit", "-m", "Commit B: append beta to notes.txt"], cwd=local_repo, env=env)
        commit_b = run_cmd(["git", "rev-parse", "HEAD"], cwd=local_repo, env=env).stdout.strip()

        # Create branch topic at B
        run_cmd(["git", "branch", "topic"], cwd=local_repo, env=env)

        # Commit C: adds todo.txt with "one\n"
        todo_file = local_repo / "todo.txt"
        with open(todo_file, "w", encoding="utf-8") as f:
            f.write("one\n")
        run_cmd(["git", "add", "todo.txt"], cwd=local_repo, env=env)
        run_cmd(["git", "commit", "-m", "Commit C: add todo.txt"], cwd=local_repo, env=env)
        commit_c = run_cmd(["git", "rev-parse", "HEAD"], cwd=local_repo, env=env).stdout.strip()

        # Push main and topic to local bare remote
        run_cmd(["git", "push", "origin", "main"], cwd=local_repo, env=env)
        run_cmd(["git", "push", "origin", "topic"], cwd=local_repo, env=env)

        # Switch to branch topic
        run_cmd(["git", "checkout", "topic"], cwd=local_repo, env=env)
        active_branch_before = run_cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=local_repo, env=env).stdout.strip()

        # Test behavior when current branch is topic: attempting to delete topic must fail
        attempt_del = subprocess.run(
            ["git", "branch", "-d", "topic"],
            cwd=local_repo,
            env=env,
            capture_output=True,
            text=True
        )
        del_failed_as_expected = (attempt_del.returncode != 0)
        del_fail_msg = attempt_del.stderr.strip()

        # Execute guide commands:
        # 1. git checkout main
        run_cmd(["git", "checkout", "main"], cwd=local_repo, env=env)
        active_branch_after_checkout = run_cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=local_repo, env=env).stdout.strip()

        # 2. git merge topic
        merge_res = run_cmd(["git", "merge", "topic"], cwd=local_repo, env=env)

        # 3. git branch -d topic
        del_success = run_cmd(["git", "branch", "-d", "topic"], cwd=local_repo, env=env)

        # Inspect local branches
        branches_res = run_cmd(["git", "branch"], cwd=local_repo, env=env).stdout.strip().splitlines()
        local_branches = [b.strip().replace("* ", "") for b in branches_res]

        # Inspect refs
        main_ref = run_cmd(["git", "rev-parse", "refs/heads/main"], cwd=local_repo, env=env).stdout.strip()
        remote_main_ref = run_cmd(["git", "rev-parse", "refs/remotes/origin/main"], cwd=local_repo, env=env).stdout.strip()
        remote_topic_ref = run_cmd(["git", "rev-parse", "refs/remotes/origin/topic"], cwd=local_repo, env=env).stdout.strip()

        # Delete remote topic branch
        del_remote = run_cmd(["git", "push", "origin", "--delete", "topic"], cwd=local_repo, env=env)
        remote_branches_after = run_cmd(["git", "branch", "-r"], cwd=local_repo, env=env).stdout.strip()

        # Assertions
        assertions = [
            {
                "fact": "Attempting git branch -d topic while checked out on topic fails with non-zero exit",
                "passed": del_failed_as_expected and "cannot delete branch" in del_fail_msg.lower(),
                "details": f"Exit code: {attempt_del.returncode}, Stderr: {del_fail_msg}"
            },
            {
                "fact": "Intended local ref refs/heads/topic was successfully deleted",
                "passed": "topic" not in local_branches,
                "details": f"Remaining local branches: {local_branches}"
            },
            {
                "fact": "Unrelated local ref refs/heads/main remained fixed at Commit C",
                "passed": main_ref == commit_c,
                "details": f"Expected: {commit_c}, Actual: {main_ref}"
            },
            {
                "fact": "Remote tracking ref origin/main remained fixed and unaffected",
                "passed": remote_main_ref == commit_c,
                "details": f"Expected: {commit_c}, Actual: {remote_main_ref}"
            },
            {
                "fact": "Remote branch topic was independently removed only upon explicit remote deletion",
                "passed": "origin/topic" not in remote_branches_after and remote_topic_ref == commit_b,
                "details": f"Pre-deletion remote topic was at {commit_b}, Remaining remotes: {remote_branches_after}"
            }
        ]

        all_passed = all(a["passed"] for a in assertions)

        evidence_data = {
            "task_id": "R03-T024",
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
                "commit_a_hash": commit_a,
                "commit_b_hash": commit_b,
                "commit_c_hash": commit_c,
                "active_branch_before": active_branch_before,
                "del_on_topic_returncode": attempt_del.returncode,
                "active_branch_after_checkout": active_branch_after_checkout,
                "remaining_local_branches": local_branches,
                "main_ref_hash": main_ref,
                "remote_main_ref_hash": remote_main_ref
            },
            "assertions": assertions,
            "overall_status": "PASSED" if all_passed else "FAILED"
        }

        with open(evidence_file, "w", encoding="utf-8") as ef:
            json.dump(evidence_data, ef, indent=2)

        results_text = [
            "=== Test Results for Task R03-T024 ===",
            "Student: Mantramurthy Kowshik (2601010428)",
            f"Git Version: {git_ver}",
            f"Python Version: {python_ver}",
            f"Commit A: {commit_a}",
            f"Commit B (topic created here): {commit_b}",
            f"Commit C (main):               {commit_c}",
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
