#!/usr/bin/env python3
"""
Automated verification script for Task R03-T043:
Git commit amending and branch/remote reference semantics.

Verifies:
1. Setup of temporary local Git repository and local bare remote (file:// URL).
2. Author Course Student <student@example.invalid>.
3. Commits:
   - A: creates notes.txt with "alpha\\n"
   - B: appends "beta\\n" to notes.txt
   - branch topic created at B
   - C: adds todo.txt with "one\\n" on main
4. Push of main and topic to local bare remote origin.
5. Execution of git commit --amend on branch topic.
6. Assertions verifying:
   - Intended local ref (refs/heads/topic) changed to amended commit.
   - Unrelated local ref (refs/heads/main) remained fixed at Commit C.
   - Unrelated remote ref (refs/remotes/origin/main) remained fixed at Commit C.
   - Remote-tracking ref refs/remotes/origin/topic diverged from local topic.
   - File and tree contents on main and topic match expected state.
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
        "task_id": "R03-T043",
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
            "feature_branch": "topic",
            "commit_a_content": "alpha\n",
            "commit_b_content": "beta\n",
            "commit_c_content": "one\n",
        },
        "steps": [],
        "assertions": [],
        "status": "IN_PROGRESS",
    }

    with tempfile.TemporaryDirectory(prefix="git_amend_test_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        bare_remote_dir = tmp_path / "remote.git"
        repo_dir = tmp_path / "repo"

        # 1. Initialize local bare remote
        bare_remote_dir.mkdir()
        run_cmd(["git", "init", "--bare", "-b", "main"], cwd=bare_remote_dir)

        # 2. Set up local working repository
        repo_dir.mkdir()
        git_env = os.environ.copy()
        git_env["GIT_AUTHOR_NAME"] = "Shashi Kant Yadav"
        git_env["GIT_AUTHOR_EMAIL"] = "shashi.y26329@nst.rishihood.edu.in"
        git_env["GIT_COMMITTER_NAME"] = "Shashi Kant Yadav"
        git_env["GIT_COMMITTER_EMAIL"] = "shashi.y26329@nst.rishihood.edu.in"
        git_env["LC_ALL"] = "C"

        run_cmd(["git", "init", "-b", "main"], cwd=repo_dir, env=git_env)
        run_cmd(["git", "config", "user.name", "Shashi Kant Yadav"], cwd=repo_dir, env=git_env)
        run_cmd(["git", "config", "user.email", "shashi.y26329@nst.rishihood.edu.in"], cwd=repo_dir, env=git_env)

        # Add local bare remote using file:// URL
        remote_url = f"file://{bare_remote_dir.resolve()}"
        run_cmd(["git", "remote", "add", "origin", remote_url], cwd=repo_dir, env=git_env)

        # Commit A: creates notes.txt with "alpha\n"
        notes_path = repo_dir / "notes.txt"
        notes_path.write_text("alpha\n", encoding="utf-8")
        run_cmd(["git", "add", "notes.txt"], cwd=repo_dir, env=git_env)
        run_cmd(["git", "commit", "-m", "Commit A: create notes.txt with alpha"], cwd=repo_dir, env=git_env)
        commit_a_hash = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=git_env).stdout.strip()

        # Commit B: appends "beta\n" to notes.txt
        with notes_path.open("a", encoding="utf-8") as f:
            f.write("beta\n")
        run_cmd(["git", "add", "notes.txt"], cwd=repo_dir, env=git_env)
        run_cmd(["git", "commit", "-m", "Commit B: append beta to notes.txt"], cwd=repo_dir, env=git_env)
        commit_b_hash = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=git_env).stdout.strip()

        # Create branch topic at B
        run_cmd(["git", "branch", "topic", commit_b_hash], cwd=repo_dir, env=git_env)

        # Commit C: adds todo.txt with "one\n" on main
        todo_path = repo_dir / "todo.txt"
        todo_path.write_text("one\n", encoding="utf-8")
        run_cmd(["git", "add", "todo.txt"], cwd=repo_dir, env=git_env)
        run_cmd(["git", "commit", "-m", "Commit C: add todo.txt with one"], cwd=repo_dir, env=git_env)
        commit_c_hash = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=git_env).stdout.strip()
        tree_c_hash = run_cmd(["git", "rev-parse", "HEAD^{tree}"], cwd=repo_dir, env=git_env).stdout.strip()

        # Push main and topic to origin
        run_cmd(["git", "push", "-u", "origin", "main", "topic"], cwd=repo_dir, env=git_env)

        origin_main_before = run_cmd(["git", "rev-parse", "refs/remotes/origin/main"], cwd=repo_dir, env=git_env).stdout.strip()
        origin_topic_before = run_cmd(["git", "rev-parse", "refs/remotes/origin/topic"], cwd=repo_dir, env=git_env).stdout.strip()

        evidence["inputs"]["commit_a_hash"] = commit_a_hash
        evidence["inputs"]["commit_b_hash"] = commit_b_hash
        evidence["inputs"]["commit_c_hash"] = commit_c_hash
        evidence["inputs"]["tree_c_hash"] = tree_c_hash
        evidence["inputs"]["origin_main_before"] = origin_main_before
        evidence["inputs"]["origin_topic_before"] = origin_topic_before

        assert origin_main_before == commit_c_hash
        assert origin_topic_before == commit_b_hash

        # 3. Switch to branch topic and amend Commit B
        run_cmd(["git", "checkout", "topic"], cwd=repo_dir, env=git_env)
        head_branch_before = run_cmd(["git", "symbolic-ref", "--short", "HEAD"], cwd=repo_dir, env=git_env).stdout.strip()
        assert head_branch_before == "topic"

        # Make a change on topic to amend into Commit B
        with notes_path.open("a", encoding="utf-8") as f:
            f.write("gamma\n")
        run_cmd(["git", "add", "notes.txt"], cwd=repo_dir, env=git_env)

        # Run git commit --amend
        amend_res = run_cmd(
            ["git", "commit", "--amend", "-m", "Commit B amended: append beta and gamma"],
            cwd=repo_dir,
            env=git_env,
        )
        amended_b_hash = run_cmd(["git", "rev-parse", "refs/heads/topic"], cwd=repo_dir, env=git_env).stdout.strip()
        tree_amended_topic = run_cmd(["git", "rev-parse", "refs/heads/topic^{tree}"], cwd=repo_dir, env=git_env).stdout.strip()

        evidence["steps"].append({
            "step": "git_commit_amend_on_topic",
            "amended_commit_hash": amended_b_hash,
            "output": amend_res.stdout.strip(),
        })

        # Capture post-amend states of all relevant refs
        local_main_after = run_cmd(["git", "rev-parse", "refs/heads/main"], cwd=repo_dir, env=git_env).stdout.strip()
        local_main_tree_after = run_cmd(["git", "rev-parse", "refs/heads/main^{tree}"], cwd=repo_dir, env=git_env).stdout.strip()
        origin_main_after = run_cmd(["git", "rev-parse", "refs/remotes/origin/main"], cwd=repo_dir, env=git_env).stdout.strip()
        origin_topic_after = run_cmd(["git", "rev-parse", "refs/remotes/origin/topic"], cwd=repo_dir, env=git_env).stdout.strip()

        # 4. Assertions:
        # Fact 1: Intended ref (refs/heads/topic) changed
        fact_1 = {
            "fact": "Intended local ref (refs/heads/topic) changed to new amended commit",
            "initial_commit_b": commit_b_hash,
            "amended_commit": amended_b_hash,
            "passed": bool(amended_b_hash != commit_b_hash),
        }
        assert fact_1["passed"], "Amended commit hash should differ from original commit B"
        evidence["assertions"].append(fact_1)

        # Fact 2: Unrelated local ref (refs/heads/main) stayed fixed at Commit C
        fact_2 = {
            "fact": "Unrelated local ref (refs/heads/main) remained fixed at Commit C",
            "expected_commit": commit_c_hash,
            "actual_commit": local_main_after,
            "expected_tree": tree_c_hash,
            "actual_tree": local_main_tree_after,
            "passed": bool(local_main_after == commit_c_hash and local_main_tree_after == tree_c_hash),
        }
        assert fact_2["passed"], f"main ref moved unexpectedly: expected {commit_c_hash}, got {local_main_after}"
        evidence["assertions"].append(fact_2)

        # Fact 3: Unrelated remote ref (refs/remotes/origin/main) stayed fixed at Commit C
        fact_3 = {
            "fact": "Unrelated remote-tracking ref (refs/remotes/origin/main) remained fixed at Commit C",
            "expected": commit_c_hash,
            "actual": origin_main_after,
            "passed": bool(origin_main_after == commit_c_hash),
        }
        assert fact_3["passed"], f"origin/main moved unexpectedly: expected {commit_c_hash}, got {origin_main_after}"
        evidence["assertions"].append(fact_3)

        # Fact 4: Remote tracking ref (origin/topic) stayed at original B, diverging from local topic
        fact_4 = {
            "fact": "Remote tracking ref (refs/remotes/origin/topic) diverged from local topic and stayed at Commit B",
            "expected_remote_topic": commit_b_hash,
            "actual_remote_topic": origin_topic_after,
            "passed": bool(origin_topic_after == commit_b_hash and origin_topic_after != amended_b_hash),
        }
        assert fact_4["passed"], "origin/topic should remain at Commit B until explicitly force-pushed"
        evidence["assertions"].append(fact_4)

        # Fact 5: File and tree content verification on both branches
        notes_topic_content = notes_path.read_text(encoding="utf-8")
        todo_topic_exists = todo_path.exists()

        # Switch back to main to inspect its working tree
        run_cmd(["git", "checkout", "main"], cwd=repo_dir, env=git_env)
        notes_main_content = notes_path.read_text(encoding="utf-8")
        todo_main_content = todo_path.read_text(encoding="utf-8")

        fact_5 = {
            "fact": "Working tree and file contents strictly preserved across branches",
            "topic_notes": notes_topic_content,
            "topic_has_todo": todo_topic_exists,
            "main_notes": notes_main_content,
            "main_todo": todo_main_content,
            "passed": bool(
                notes_topic_content == "alpha\nbeta\ngamma\n"
                and not todo_topic_exists
                and notes_main_content == "alpha\nbeta\n"
                and todo_main_content == "one\n"
            ),
        }
        assert fact_5["passed"], "Branch file content discrepancy"
        evidence["assertions"].append(fact_5)

        evidence["status"] = "PASSED"

    # Write evidence and human-readable results
    base_dir.mkdir(parents=True, exist_ok=True)
    with evidence_file.open("w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)

    with results_file.open("w", encoding="utf-8") as f:
        f.write("=== Task R03-T043 Verification Results ===\n")
        f.write(f"Status: {evidence['status']}\n")
        f.write(f"Student: {evidence['student']['name']} ({evidence['student']['roll_no']})\n")
        f.write(f"Email: {evidence['student']['email']}\n")
        f.write(f"Git Version: {git_ver}\n")
        f.write(f"Python Version: {python_ver}\n\n")
        f.write("Assertions:\n")
        for i, assertion in enumerate(evidence["assertions"], start=1):
            f.write(f"[{'PASS' if assertion['passed'] else 'FAIL'}] Fact {i}: {assertion['fact']}\n")

    print(f"Task R03-T043 verification PASSED with {len(evidence['assertions'])} assertions.")


if __name__ == "__main__":
    main()
