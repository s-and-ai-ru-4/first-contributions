#!/usr/bin/env python3
"""
Automated verification script for Task R03-T040:
Worked teaching exercise for removing a branch from your repository.

Verifies:
1. Setup of temporary local Git repository with branch main:
   - Commit A: notes.txt = 'alpha\\n'
   - Commit B: append 'beta\\n' to notes.txt
   - Branch topic created at Commit B
   - Commit C: todo.txt = 'one\\n' on main
   - Author: Shashi Kant Yadav <shashi.y26329@nst.rishihood.edu.in>
2. Exercise execution:
   - git checkout main
   - git branch -d topic
3. State facts verified:
   - refs/heads/topic reference is deleted
   - Commit B object is preserved in the object store
   - Commit B remains reachable as an ancestor of main
   - refs/heads/main commit hash and root tree remain invariant at Commit C
   - Working tree and index remain completely clean and files match expected state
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

    evidence = {
        "task_id": "R03-T040",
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
            "deleted_branch": "topic",
            "commit_a_content": "alpha\n",
            "commit_b_content": "beta\n",
            "commit_c_content": "one\n",
        },
        "predictions": {
            "ref_state": "refs/heads/topic will be deleted successfully by git branch -d because commit B is reachable from main",
            "object_state": "Commit B object will remain preserved in object store as an ancestor of main",
            "worktree_state": "main index and worktree will remain unchanged containing notes.txt and todo.txt",
        },
        "steps": [],
        "assertions": [],
        "status": "IN_PROGRESS",
    }

    with tempfile.TemporaryDirectory(prefix="git_remove_branch_") as tmp_dir:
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

        # Verify topic branch exists before deletion
        topic_before = run_cmd(["git", "rev-parse", "refs/heads/topic"], cwd=repo_dir, env=git_env).stdout.strip()
        assert topic_before == commit_b_hash, "topic branch should point to Commit B"

        # 2. Execute exercise operations: git checkout main && git branch -d topic
        checkout_res = run_cmd(["git", "checkout", "main"], cwd=repo_dir, env=git_env)
        delete_res = run_cmd(["git", "branch", "-d", "topic"], cwd=repo_dir, env=git_env)

        evidence["steps"].append({
            "step": "checkout_main",
            "command": "git checkout main",
            "output": checkout_res.stdout.strip(),
        })
        evidence["steps"].append({
            "step": "delete_branch_topic",
            "command": "git branch -d topic",
            "output": delete_res.stdout.strip(),
        })

        # 3. Post-deletion state facts
        # Fact 1: refs/heads/topic reference is deleted
        check_ref_res = run_cmd(["git", "rev-parse", "--verify", "refs/heads/topic"], cwd=repo_dir, env=git_env, check=False)
        fact_1 = {
            "fact": "Reference refs/heads/topic is deleted from the repository",
            "returncode": check_ref_res.returncode,
            "passed": bool(check_ref_res.returncode != 0),
        }
        assert fact_1["passed"], "refs/heads/topic should no longer exist"
        evidence["assertions"].append(fact_1)

        # Fact 2: Commit B object is preserved in the Git object store
        cat_file_res = run_cmd(["git", "cat-file", "-e", commit_b_hash], cwd=repo_dir, env=git_env, check=False)
        fact_2 = {
            "fact": "Underlying Commit B object remains preserved in Git object store",
            "commit_b_hash": commit_b_hash,
            "returncode": cat_file_res.returncode,
            "passed": bool(cat_file_res.returncode == 0),
        }
        assert fact_2["passed"], f"Commit object {commit_b_hash} must still exist in object store"
        evidence["assertions"].append(fact_2)

        # Fact 3: Commit B remains reachable as an ancestor of main
        ancestor_res = run_cmd(["git", "merge-base", "--is-ancestor", commit_b_hash, "main"], cwd=repo_dir, env=git_env, check=False)
        fact_3 = {
            "fact": "Commit B is reachable as an ancestor of refs/heads/main",
            "passed": bool(ancestor_res.returncode == 0),
        }
        assert fact_3["passed"], "Commit B must remain reachable through main's history"
        evidence["assertions"].append(fact_3)

        # Fact 4: refs/heads/main ref and tree remain invariant at Commit C
        main_commit_after = run_cmd(["git", "rev-parse", "refs/heads/main"], cwd=repo_dir, env=git_env).stdout.strip()
        main_tree_after = run_cmd(["git", "rev-parse", "refs/heads/main^{tree}"], cwd=repo_dir, env=git_env).stdout.strip()
        fact_4 = {
            "fact": "Branch refs/heads/main remains fixed at Commit C with identical tree",
            "expected_commit": commit_c_hash,
            "actual_commit": main_commit_after,
            "expected_tree": tree_c_hash,
            "actual_tree": main_tree_after,
            "passed": bool(main_commit_after == commit_c_hash and main_tree_after == tree_c_hash),
        }
        assert fact_4["passed"], "main ref moved unexpectedly"
        evidence["assertions"].append(fact_4)

        # Fact 5: Working tree and status remain clean and intact
        status_after = run_cmd(["git", "status", "--porcelain"], cwd=repo_dir, env=git_env).stdout.strip()
        notes_after = notes_path.read_text(encoding="utf-8")
        todo_after = todo_path.read_text(encoding="utf-8")
        fact_5 = {
            "fact": "Working tree retains Commit C files cleanly (notes.txt = alpha\\nbeta\\n, todo.txt = one\\n)",
            "status_output": status_after,
            "passed": bool(
                status_after == ""
                and notes_after == "alpha\nbeta\n"
                and todo_after == "one\n"
            ),
        }
        assert fact_5["passed"], "Working tree state mismatch"
        evidence["assertions"].append(fact_5)

        evidence["status"] = "PASSED"

    # Save evidence and human-readable results
    base_dir.mkdir(parents=True, exist_ok=True)
    with evidence_file.open("w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)

    with results_file.open("w", encoding="utf-8") as f:
        f.write("=== Task R03-T040 Verification Results ===\n")
        f.write(f"Status: {evidence['status']}\n")
        f.write(f"Student: {evidence['student']['name']} ({evidence['student']['roll_no']})\n")
        f.write(f"Email: {evidence['student']['email']}\n")
        f.write(f"Git Version: {git_ver}\n")
        f.write(f"Python Version: {python_ver}\n\n")
        f.write("Predictions Checked Against Real State:\n")
        for key, val in evidence["predictions"].items():
            f.write(f"  {key}: {val}\n")
        f.write("\nAssertions:\n")
        for i, assertion in enumerate(evidence["assertions"], start=1):
            f.write(f"[{'PASS' if assertion['passed'] else 'FAIL'}] Fact {i}: {assertion['fact']}\n")

    print(f"Task R03-T040 verification PASSED with {len(evidence['assertions'])} assertions.")


if __name__ == "__main__":
    main()
