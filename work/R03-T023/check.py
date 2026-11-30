#!/usr/bin/env python3
"""
Automated verification script for Task R03-T023:
Teach recovery from the operation: reverting a commit.

Student: Mantramurthy Kowshik (2601010428)
Task: R03-T023
Repository: https://github.com/s-and-ai-ru-4/first-contributions
Target Guide: docs/additional-material/git_workflow_scenarios/reverting-a-commit.md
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

        # Step 1: Initialize temporary repository on branch main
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

        # Commit C: adds todo.txt with "one\n"
        todo_file = repo_dir / "todo.txt"
        todo_file.write_text("one\n")
        run_cmd(["git", "add", "todo.txt"], cwd=repo_dir, env=env)
        run_cmd(["git", "commit", "-m", "Commit C: adds todo.txt with one"], cwd=repo_dir, env=env)
        commit_c = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()
        tree_c = run_cmd(["git", "rev-parse", "HEAD^{tree}"], cwd=repo_dir, env=env).stdout.strip()

        # Step 2: Demonstrate a reversible mistake associated with the guide
        # Mistake: The user accidentally reverts Commit C
        run_cmd(["git", "revert", "--no-edit", commit_c], cwd=repo_dir, env=env)
        revert_commit = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()
        revert_tree = run_cmd(["git", "rev-parse", "HEAD^{tree}"], cwd=repo_dir, env=env).stdout.strip()

        # Check mistake state: todo.txt was removed by the revert
        assert not todo_file.exists(), "Mistake step failed: todo.txt should be absent after reverting commit C"
        assert revert_tree != tree_c, "Tree hash should change after revert"

        # Step 3: Recover the original file/commit state using documented Git mechanism
        # Documented mechanism: Revert the revert commit (git revert <revert_commit_hash>)
        run_cmd(["git", "revert", "--no-edit", revert_commit], cwd=repo_dir, env=env)
        recovered_commit = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()
        recovered_tree = run_cmd(["git", "rev-parse", "HEAD^{tree}"], cwd=repo_dir, env=env).stdout.strip()
        recovered_status = run_cmd(["git", "status", "--porcelain"], cwd=repo_dir, env=env).stdout.strip()
        topic_ref = run_cmd(["git", "rev-parse", "refs/heads/topic"], cwd=repo_dir, env=env).stdout.strip()

        # Meaningful assertions:
        assertions = []

        # 1. Recovered tree matches original pre-revert Commit C tree hash
        fact1 = (recovered_tree == tree_c)
        assertions.append({
            "fact": "Recovered tree hash matches pre-mistake Commit C tree hash",
            "passed": fact1,
            "details": f"Expected tree: {tree_c}, Recovered tree: {recovered_tree}"
        })
        assert fact1, "Assertion 1 failed: Recovered tree hash does not match original"

        # 2. File contents restored completely
        fact2 = (notes_file.read_text() == "alpha\nbeta\n" and todo_file.exists() and todo_file.read_text() == "one\n")
        assertions.append({
            "fact": "Restored file contents match expected strings exactly",
            "passed": fact2,
            "details": "notes.txt: 'alpha\\nbeta\\n', todo.txt: 'one\\n'"
        })
        assert fact2, "Assertion 2 failed: Restored file contents mismatch"

        # 3. Topic branch remained untouched at Commit B
        fact3 = (topic_ref == commit_b)
        assertions.append({
            "fact": "Topic branch pointer remained untouched at Commit B",
            "passed": fact3,
            "details": f"Expected: {commit_b}, Actual: {topic_ref}"
        })
        assert fact3, "Assertion 3 failed: Topic branch was modified"

        # 4. Clean index and working tree after recovery
        fact4 = (recovered_status == "")
        assertions.append({
            "fact": "Working tree and index are clean with zero unstaged changes",
            "passed": fact4,
            "details": f"Status output length: {len(recovered_status)}"
        })
        assert fact4, "Assertion 4 failed: Working directory is not clean"

        # 5. Alternate recovery path verification (using git reset --hard to un-do local revert)
        # Verify that ORIG_HEAD or reset can also return directly to commit_c
        run_cmd(["git", "reset", "--hard", commit_c], cwd=repo_dir, env=env)
        direct_reset_commit = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()
        fact5 = (direct_reset_commit == commit_c)
        assertions.append({
            "fact": "Local unpushed revert can alternatively be reset directly to commit C",
            "passed": fact5,
            "details": f"Reset commit: {direct_reset_commit}, Target: {commit_c}"
        })
        assert fact5, "Assertion 5 failed: Direct reset to commit C failed"

        # Compile evidence data
        evidence = {
            "task_id": "R03-T023",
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
                "tree_c_hash": tree_c,
                "revert_commit_hash": revert_commit,
                "revert_tree_hash": revert_tree,
                "recovered_commit_hash": recovered_commit,
                "recovered_tree_hash": recovered_tree
            },
            "assertions": assertions,
            "overall_status": "PASSED"
        }

        with open(evidence_file, "w", encoding="utf-8") as ef:
            json.dump(evidence, ef, indent=2)

        results_text = [
            f"=== Test Results for Task R03-T023 ===",
            f"Student: Mantramurthy Kowshik (2601010428)",
            f"Git Version: {git_ver}",
            f"Python Version: {python_ver}",
            f"Pre-revert Commit C: {commit_c} (tree: {tree_c})",
            f"Revert Commit:       {revert_commit} (tree: {revert_tree})",
            f"Recovered Commit:    {recovered_commit} (tree: {recovered_tree})",
            "",
            "Assertions:"
        ]
        for idx, a in enumerate(assertions, 1):
            results_text.append(f"  [{'PASS' if a['passed'] else 'FAIL'}] #{idx}: {a['fact']}")
            results_text.append(f"         Details: {a['details']}")

        results_text.append("")
        results_text.append("OVERALL: PASSED")
        results_text.append("")

        with open(results_file, "w", encoding="utf-8") as rf:
            rf.write("\n".join(results_text))

        print("\n".join(results_text))


if __name__ == "__main__":
    main()
