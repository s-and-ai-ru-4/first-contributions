#!/usr/bin/env python3
"""
Automated verification script for Task R03-T033:
Recovery from operation: moving a commit to a different branch.

Student: Krrish Raj (2601010426)
Task: R03-T033
Repository: https://github.com/s-and-ai-ru-4/first-contributions
Target Guide: docs/additional-material/git_workflow_scenarios/moving-a-commit-to-a-different-branch.md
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

        env = os.environ.copy()
        env["GIT_AUTHOR_NAME"] = "Course Student"
        env["GIT_AUTHOR_EMAIL"] = "student@example.invalid"
        env["GIT_COMMITTER_NAME"] = "Course Student"
        env["GIT_COMMITTER_EMAIL"] = "student@example.invalid"
        env["GIT_CONFIG_GLOBAL"] = str(Path(tmpdir) / ".gitconfig")
        (Path(tmpdir) / ".gitconfig").touch()

        # Step 1: Initialize repository on branch main
        run_cmd(["git", "init", "-b", "main"], cwd=repo_dir, env=env)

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
        commit_c = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()
        tree_c = run_cmd(["git", "rev-parse", "HEAD^{tree}"], cwd=repo_dir, env=env).stdout.strip()

        # Step 2: Demonstrate a reversible mistake
        # Operator intends to soft-reset or move commit, but runs git reset --hard HEAD~1
        run_cmd(["git", "reset", "--hard", "HEAD~1"], cwd=repo_dir, env=env)
        mistake_commit = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()
        orig_head_ref = run_cmd(["git", "rev-parse", "ORIG_HEAD"], cwd=repo_dir, env=env).stdout.strip()

        assert mistake_commit == commit_b, "Mistake step did not reset main to commit B"
        assert not todo_file.exists(), "todo.txt should have been removed by hard reset"

        # Step 3: Recover using documented Git mechanism (git reset --hard ORIG_HEAD)
        run_cmd(["git", "reset", "--hard", "ORIG_HEAD"], cwd=repo_dir, env=env)
        recovered_commit = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()
        recovered_tree = run_cmd(["git", "rev-parse", "HEAD^{tree}"], cwd=repo_dir, env=env).stdout.strip()
        recovered_status = run_cmd(["git", "status", "--porcelain"], cwd=repo_dir, env=env).stdout.strip()
        topic_ref = run_cmd(["git", "rev-parse", "refs/heads/topic"], cwd=repo_dir, env=env).stdout.strip()

        # Meaningful assertions:
        assertions = []

        # 1. Recovered commit SHA matches pre-mistake Commit C exactly
        fact1 = (recovered_commit == commit_c)
        assertions.append({
            "fact": "Recovered HEAD commit hash matches original Commit C SHA",
            "passed": fact1,
            "details": f"Expected: {commit_c}, Actual: {recovered_commit}"
        })
        assert fact1, "Assertion 1 failed: Recovered commit hash mismatch"

        # 2. Recovered root tree matches original tree hash
        fact2 = (recovered_tree == tree_c)
        assertions.append({
            "fact": "Recovered root tree hash matches original Commit C tree hash",
            "passed": fact2,
            "details": f"Expected: {tree_c}, Actual: {recovered_tree}"
        })
        assert fact2, "Assertion 2 failed: Recovered tree hash mismatch"

        # 3. File contents restored completely
        fact3 = (notes_file.read_text() == "alpha\nbeta\n" and todo_file.read_text() == "one\n")
        assertions.append({
            "fact": "Restored file contents match expected strings exactly",
            "passed": fact3,
            "details": "notes.txt: 'alpha\\nbeta\\n', todo.txt: 'one\\n'"
        })
        assert fact3, "Assertion 3 failed: File contents mismatch after recovery"

        # 4. Topic branch remained untouched at Commit B
        fact4 = (topic_ref == commit_b)
        assertions.append({
            "fact": "Topic branch pointer remained safely at Commit B",
            "passed": fact4,
            "details": f"Expected: {commit_b}, Actual: {topic_ref}"
        })
        assert fact4, "Assertion 4 failed: Topic branch altered during recovery"

        # 5. Clean index after recovery
        fact5 = (recovered_status == "")
        assertions.append({
            "fact": "Working tree and index are clean with zero unstaged changes",
            "passed": fact5,
            "details": f"Status output length: {len(recovered_status)}"
        })
        assert fact5, "Assertion 5 failed: Unclean working tree after recovery"

        # Compile evidence data
        evidence = {
            "task_id": "R03-T033",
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
            "inputs": {
                "commit_a_hash": commit_a,
                "commit_b_hash": commit_b,
                "commit_c_hash": commit_c,
                "tree_c_hash": tree_c,
                "mistake_commit_hash": mistake_commit,
                "orig_head_hash": orig_head_ref,
                "recovered_commit_hash": recovered_commit,
                "recovered_tree_hash": recovered_tree
            },
            "assertions": assertions,
            "status": "PASSED"
        }

        with open(evidence_file, "w") as f:
            json.dump(evidence, f, indent=2)

        # Generate human-readable results.txt
        results_lines = [
            "=== Task R03-T033 Verification Results ===",
            "Status: PASSED",
            f"Git Version: {git_ver}",
            f"Python Version: {python_ver}",
            "",
            "Assertions Verified:"
        ]
        for i, a in enumerate(assertions, 1):
            results_lines.append(f"[{'PASS' if a['passed'] else 'FAIL'}] Fact {i}: {a['fact']}")
            results_lines.append(f"  Details: {a['details']}")

        results_lines.append("\nRecovery Verified:")
        results_lines.append(f"- Original Commit C: {commit_c}")
        results_lines.append(f"- Pre-recovery (Mistake) Tip: {mistake_commit}")
        results_lines.append(f"- ORIG_HEAD Reference: {orig_head_ref}")
        results_lines.append(f"- Restored Commit Tip: {recovered_commit}")
        results_lines.append(f"- Restored Root Tree: {recovered_tree}")

        results_file.write_text("\n".join(results_lines) + "\n")
        print("\n".join(results_lines))
        return 0


if __name__ == "__main__":
    sys.exit(main())
