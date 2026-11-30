#!/usr/bin/env python3
"""
Automated verification script for Task R03-T027:
Explain a real command failure: removing a file with git rm --cached.

Student: Mantramurthy Kowshik (2601010428)
Task: R03-T027
Repository: https://github.com/s-and-ai-ru-4/first-contributions
Target Guide: docs/additional-material/git_workflow_scenarios/removing-a-file.md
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
        repo_dir = Path(temp_root) / "repo"
        repo_dir.mkdir()

        env = os.environ.copy()
        env["GIT_AUTHOR_NAME"] = "Course Student"
        env["GIT_AUTHOR_EMAIL"] = "student@example.invalid"
        env["GIT_COMMITTER_NAME"] = "Course Student"
        env["GIT_COMMITTER_EMAIL"] = "student@example.invalid"

        git_ver = run_cmd(["git", "--version"], cwd=repo_dir).stdout.strip()
        python_ver = sys.version.replace("\n", " ")

        # Initialize repo with branch main
        run_cmd(["git", "init", "-b", "main"], cwd=repo_dir, env=env)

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
        run_cmd(["git", "commit", "-m", "Commit B: append beta to notes.txt"], cwd=repo_dir, env=env)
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

        # Construct violated precondition:
        # 1. Modify notes.txt and stage it into the index (index differs from HEAD)
        with open(notes_file, "w", encoding="utf-8") as f:
            f.write("alpha\nbeta\nstaged modification\n")
        run_cmd(["git", "add", "notes.txt"], cwd=repo_dir, env=env)

        # 2. Further modify working tree so staged content differs from both HEAD and worktree
        working_tree_content = "alpha\nbeta\nstaged modification\nuncommitted extra edit\n"
        with open(notes_file, "w", encoding="utf-8") as f:
            f.write(working_tree_content)

        # Attempt git rm --cached notes.txt without -f (Violated Precondition)
        bad_rm = subprocess.run(
            ["git", "rm", "--cached", "notes.txt"],
            cwd=repo_dir,
            env=env,
            capture_output=True,
            text=True
        )
        bad_exit_code = bad_rm.returncode
        bad_stderr = bad_rm.stderr.strip()

        # Corrected command: smallest correction is adding -f flag
        repaired_rm = run_cmd(
            ["git", "rm", "--cached", "-f", "notes.txt"],
            cwd=repo_dir,
            env=env
        )

        # Inspect resulting state
        # 1. notes.txt is removed from index (staged deletion)
        status_porcelain = run_cmd(["git", "status", "--porcelain"], cwd=repo_dir, env=env).stdout.strip()
        # In git status: "D  notes.txt" or "D  notes.txt\n?? notes.txt"
        index_files = run_cmd(["git", "ls-files"], cwd=repo_dir, env=env).stdout.strip().splitlines()

        # 2. notes.txt still exists on disk with its full working tree content
        file_still_on_disk = notes_file.exists()
        with open(notes_file, "r", encoding="utf-8") as f:
            content_on_disk = f.read()

        # 3. Unrelated file todo.txt remains tracked in index
        todo_in_index = "todo.txt" in index_files

        # 4. Topic branch remains untouched at Commit B
        topic_hash = run_cmd(["git", "rev-parse", "refs/heads/topic"], cwd=repo_dir, env=env).stdout.strip()

        assertions = [
            {
                "fact": "Violated precondition causes git rm --cached to fail with non-zero exit code",
                "passed": bad_exit_code != 0,
                "details": f"Exit code: {bad_exit_code}, Stderr: {bad_stderr}"
            },
            {
                "fact": "Failure diagnostic identifies staged content conflict requiring force flag",
                "passed": "staged content different from both" in bad_stderr.lower() and "-f" in bad_stderr,
                "details": f"Error category matched: {bad_stderr}"
            },
            {
                "fact": "Smallest correction (git rm --cached -f) succeeds cleanly with exit code 0",
                "passed": repaired_rm.returncode == 0,
                "details": f"Repaired command exit code: {repaired_rm.returncode}"
            },
            {
                "fact": "Target file is removed from index while retained on filesystem with intact content",
                "passed": "notes.txt" not in index_files and file_still_on_disk and content_on_disk == working_tree_content,
                "details": f"notes.txt in ls-files: {'notes.txt' in index_files}, on disk: {file_still_on_disk}, content matches worktree"
            },
            {
                "fact": "Unrelated file todo.txt remains tracked and topic branch ref stays fixed at Commit B",
                "passed": todo_in_index and topic_hash == commit_b,
                "details": f"todo.txt tracked: {todo_in_index}, topic branch: {topic_hash}"
            }
        ]

        all_passed = all(a["passed"] for a in assertions)

        evidence_data = {
            "task_id": "R03-T027",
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
                "bad_command": "git rm --cached notes.txt",
                "bad_exit_code": bad_exit_code,
                "bad_stderr": bad_stderr,
                "repaired_command": "git rm --cached -f notes.txt",
                "repaired_exit_code": repaired_rm.returncode
            },
            "assertions": assertions,
            "overall_status": "PASSED" if all_passed else "FAILED"
        }

        with open(evidence_file, "w", encoding="utf-8") as ef:
            json.dump(evidence_data, ef, indent=2)

        results_text = [
            "=== Test Results for Task R03-T027 ===",
            "Student: Mantramurthy Kowshik (2601010428)",
            f"Git Version: {git_ver}",
            f"Python Version: {python_ver}",
            f"Commit A: {commit_a}",
            f"Commit B: {commit_b}",
            f"Commit C: {commit_c}",
            f"Failed Command Exit: {bad_exit_code}",
            f"Repaired Command Exit: {repaired_rm.returncode}",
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
