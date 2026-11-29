#!/usr/bin/env python3
"""
Automated verification script for Task R03-T039:
Prerequisite clarification and branch reset verification.

Verifies:
1. Setup of temporary local Git repository with branch main:
   - Commit A: notes.txt = 'alpha\\n'
   - Commit B: append 'beta\\n' to notes.txt
   - Branch topic created at Commit B
   - Commit C: todo.txt = 'one\\n' on main
   - Author: Shashi Kant Yadav <shashi.y26329@nst.rishihood.edu.in>
2. Visible prerequisite checks before reset:
   - Repository state check (clean working tree and index)
   - Current branch check (HEAD points to topic)
   - Target ref check (main exists and points to Commit C)
   - Local configuration check (local config only, global untouched)
3. Execution of branch reset:
   - git reset --hard main on topic
4. Post-reset state facts:
   - topic ref updated to Commit C
   - topic tree matches Commit C root tree
   - Working tree files restored with todo.txt and notes.txt
   - Status remains clean
   - Global Git config untouched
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

    # Record global git configuration before test to ensure it remains untouched
    global_config_before = run_cmd(["git", "config", "--global", "-l"], cwd=base_dir, check=False).stdout.strip()

    evidence = {
        "task_id": "R03-T039",
        "student": {
            "name": "Shashi Kant Yadav",
            "roll_no": "2601010329",
            "email": "shashi.y26329@nst.rishihood.edu.in",
        },
        "tool_versions": {
            "git": git_ver,
            "python": python_ver,
        },
        "inputs": {
            "author_name": "Shashi Kant Yadav",
            "author_email": "shashi.y26329@nst.rishihood.edu.in",
            "default_branch": "main",
            "branch_to_reset": "topic",
            "commit_a_content": "alpha\n",
            "commit_b_content": "beta\n",
            "commit_c_content": "one\n",
        },
        "prerequisites": [],
        "steps": [],
        "assertions": [],
        "status": "IN_PROGRESS",
    }

    with tempfile.TemporaryDirectory(prefix="git_reset_branch_") as tmp_dir:
        repo_dir = Path(tmp_dir) / "repo"
        repo_dir.mkdir()

        git_env = os.environ.copy()
        git_env["GIT_AUTHOR_NAME"] = "Shashi Kant Yadav"
        git_env["GIT_AUTHOR_EMAIL"] = "shashi.y26329@nst.rishihood.edu.in"
        git_env["GIT_COMMITTER_NAME"] = "Shashi Kant Yadav"
        git_env["GIT_COMMITTER_EMAIL"] = "shashi.y26329@nst.rishihood.edu.in"
        git_env["LC_ALL"] = "C"

        # 1. Initialize repo
        run_cmd(["git", "init", "-b", "main"], cwd=repo_dir, env=git_env)
        # Configure local-only settings
        run_cmd(["git", "config", "--local", "user.name", "Shashi Kant Yadav"], cwd=repo_dir, env=git_env)
        run_cmd(["git", "config", "--local", "user.email", "shashi.y26329@nst.rishihood.edu.in"], cwd=repo_dir, env=git_env)

        # Commit A: creates notes.txt with "alpha\n"
        notes_path = repo_dir / "notes.txt"
        notes_path.write_text("alpha\n", encoding="utf-8")
        run_cmd(["git", "add", "notes.txt"], cwd=repo_dir, env=git_env)
        run_cmd(["git", "commit", "-m", "Commit A: create notes.txt"], cwd=repo_dir, env=git_env)
        commit_a_hash = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=git_env).stdout.strip()

        # Commit B: appends "beta\n"
        with notes_path.open("a", encoding="utf-8") as f:
            f.write("beta\n")
        run_cmd(["git", "add", "notes.txt"], cwd=repo_dir, env=git_env)
        run_cmd(["git", "commit", "-m", "Commit B: append beta"], cwd=repo_dir, env=git_env)
        commit_b_hash = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=git_env).stdout.strip()

        # Create branch topic at Commit B
        run_cmd(["git", "branch", "topic", commit_b_hash], cwd=repo_dir, env=git_env)

        # Commit C: adds todo.txt with "one\n" on main
        todo_path = repo_dir / "todo.txt"
        todo_path.write_text("one\n", encoding="utf-8")
        run_cmd(["git", "add", "todo.txt"], cwd=repo_dir, env=git_env)
        run_cmd(["git", "commit", "-m", "Commit C: add todo.txt"], cwd=repo_dir, env=git_env)
        commit_c_hash = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=git_env).stdout.strip()
        tree_c_hash = run_cmd(["git", "rev-parse", "HEAD^{tree}"], cwd=repo_dir, env=git_env).stdout.strip()

        evidence["inputs"]["commit_a_hash"] = commit_a_hash
        evidence["inputs"]["commit_b_hash"] = commit_b_hash
        evidence["inputs"]["commit_c_hash"] = commit_c_hash
        evidence["inputs"]["tree_c_hash"] = tree_c_hash

        # 2. Check out branch to be reset (topic)
        run_cmd(["git", "checkout", "topic"], cwd=repo_dir, env=git_env)

        # -------------------------------------------------------------
        # Prerequisite Checks
        # -------------------------------------------------------------
        # Prereq 1: Current branch check (HEAD must point to topic)
        current_branch = run_cmd(["git", "symbolic-ref", "--short", "HEAD"], cwd=repo_dir, env=git_env).stdout.strip()
        prereq_1 = {
            "prerequisite": "Current branch (HEAD) points to the branch intended to be reset (topic)",
            "expected": "topic",
            "actual": current_branch,
            "passed": bool(current_branch == "topic"),
        }
        assert prereq_1["passed"], f"Current branch is {current_branch}, expected topic"
        evidence["prerequisites"].append(prereq_1)

        # Prereq 2: Clean working tree and index
        status_porcelain = run_cmd(["git", "status", "--porcelain"], cwd=repo_dir, env=git_env).stdout.strip()
        prereq_2 = {
            "prerequisite": "Working tree and staging area are clean with no uncommitted changes",
            "status_output": status_porcelain,
            "passed": bool(status_porcelain == ""),
        }
        assert prereq_2["passed"], "Working tree must be clean before reset"
        evidence["prerequisites"].append(prereq_2)

        # Prereq 3: Target reference exists
        target_commit = run_cmd(["git", "rev-parse", "main"], cwd=repo_dir, env=git_env).stdout.strip()
        prereq_3 = {
            "prerequisite": "Target reference (main) exists and resolves to target commit",
            "expected_commit": commit_c_hash,
            "actual_commit": target_commit,
            "passed": bool(target_commit == commit_c_hash),
        }
        assert prereq_3["passed"], "Target ref main does not resolve correctly"
        evidence["prerequisites"].append(prereq_3)

        # Prereq 4: Local-only configuration check
        local_user = run_cmd(["git", "config", "--local", "user.name"], cwd=repo_dir, env=git_env).stdout.strip()
        prereq_4 = {
            "prerequisite": "Repository configuration is scoped locally without modifying global config",
            "local_user": local_user,
            "passed": bool(local_user == "Shashi Kant Yadav"),
        }
        assert prereq_4["passed"], "Local configuration check failed"
        evidence["prerequisites"].append(prereq_4)

        # -------------------------------------------------------------
        # Execute Branch Reset: git reset --hard main
        # -------------------------------------------------------------
        reset_res = run_cmd(["git", "reset", "--hard", "main"], cwd=repo_dir, env=git_env)
        evidence["steps"].append({
            "step": "git_reset_hard_main",
            "command": "git reset --hard main",
            "output": reset_res.stdout.strip(),
        })

        # -------------------------------------------------------------
        # Post-Reset Meaningful State Assertions
        # -------------------------------------------------------------
        topic_commit_after = run_cmd(["git", "rev-parse", "refs/heads/topic"], cwd=repo_dir, env=git_env).stdout.strip()
        topic_tree_after = run_cmd(["git", "rev-parse", "refs/heads/topic^{tree}"], cwd=repo_dir, env=git_env).stdout.strip()
        post_status = run_cmd(["git", "status", "--porcelain"], cwd=repo_dir, env=git_env).stdout.strip()
        notes_content_after = notes_path.read_text(encoding="utf-8")
        todo_content_after = todo_path.read_text(encoding="utf-8") if todo_path.exists() else None

        # Fact 1: topic commit hash matches main's Commit C
        fact_1 = {
            "fact": "Branch topic commit reference matches target branch main Commit C",
            "expected": commit_c_hash,
            "actual": topic_commit_after,
            "passed": bool(topic_commit_after == commit_c_hash),
        }
        assert fact_1["passed"], f"topic commit mismatch: expected {commit_c_hash}, got {topic_commit_after}"
        evidence["assertions"].append(fact_1)

        # Fact 2: topic root tree matches Commit C root tree
        fact_2 = {
            "fact": "Branch topic root tree matches target branch main root tree",
            "expected": tree_c_hash,
            "actual": topic_tree_after,
            "passed": bool(topic_tree_after == tree_c_hash),
        }
        assert fact_2["passed"], f"topic tree mismatch: expected {tree_c_hash}, got {topic_tree_after}"
        evidence["assertions"].append(fact_2)

        # Fact 3: Working tree files match expected contents (both notes.txt and todo.txt exist)
        fact_3 = {
            "fact": "Working tree reflects Commit C files: notes.txt has alpha\\nbeta\\n and todo.txt has one\\n",
            "notes_content": notes_content_after,
            "todo_content": todo_content_after,
            "passed": bool(
                notes_content_after == "alpha\nbeta\n"
                and todo_content_after == "one\n"
            ),
        }
        assert fact_3["passed"], "Working tree files do not match Commit C contents"
        evidence["assertions"].append(fact_3)

        # Fact 4: Working tree and index are clean post-reset
        fact_4 = {
            "fact": "Working tree and staging area are clean after hard reset",
            "status_output": post_status,
            "passed": bool(post_status == ""),
        }
        assert fact_4["passed"], "Working tree is dirty after reset"
        evidence["assertions"].append(fact_4)

        # Fact 5: Global Git config was untouched
        global_config_after = run_cmd(["git", "config", "--global", "-l"], cwd=base_dir, check=False).stdout.strip()
        fact_5 = {
            "fact": "Global Git configuration remained untouched throughout the test",
            "passed": bool(global_config_after == global_config_before),
        }
        assert fact_5["passed"], "Global git configuration was modified"
        evidence["assertions"].append(fact_5)

        evidence["status"] = "PASSED"

    # Save evidence and human-readable results
    base_dir.mkdir(parents=True, exist_ok=True)
    with evidence_file.open("w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)

    with results_file.open("w", encoding="utf-8") as f:
        f.write("=== Task R03-T039 Verification Results ===\n")
        f.write(f"Status: {evidence['status']}\n")
        f.write(f"Student: {evidence['student']['name']} ({evidence['student']['roll_no']})\n")
        f.write(f"Email: {evidence['student']['email']}\n")
        f.write(f"Git Version: {git_ver}\n")
        f.write(f"Python Version: {python_ver}\n\n")
        f.write("Prerequisites Checked:\n")
        for i, prereq in enumerate(evidence["prerequisites"], start=1):
            f.write(f"[{'PASS' if prereq['passed'] else 'FAIL'}] Prereq {i}: {prereq['prerequisite']}\n")
        f.write("\nAssertions:\n")
        for i, assertion in enumerate(evidence["assertions"], start=1):
            f.write(f"[{'PASS' if assertion['passed'] else 'FAIL'}] Fact {i}: {assertion['fact']}\n")

    print(f"Task R03-T039 verification PASSED with {len(evidence['prerequisites'])} prerequisites and {len(evidence['assertions'])} assertions.")


if __name__ == "__main__":
    main()
