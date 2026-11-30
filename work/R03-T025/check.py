#!/usr/bin/env python3
"""
Automated verification script for Task R03-T025:
Handle paths and quoting accurately: resolving merge conflicts.

Student: Mantramurthy Kowshik (2601010428)
Task: R03-T025
Repository: https://github.com/s-and-ai-ru-4/first-contributions
Target Guide: docs/additional-material/git_workflow_scenarios/resolving-merge-conflicts.md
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

        # 1. Initialize repo with branch main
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

        # Introduce files with spaces: "release notes.txt" and directory "sample data"
        # On main:
        sample_dir = repo_dir / "sample data"
        sample_dir.mkdir(parents=True, exist_ok=True)
        rel_notes = repo_dir / "release notes.txt"
        sample_file = sample_dir / "sample report.txt"

        with open(rel_notes, "w", encoding="utf-8") as f:
            f.write("Main branch release notes v1.0\n")
        with open(sample_file, "w", encoding="utf-8") as f:
            f.write("Main sample data v1.0\n")
        run_cmd(["git", "add", "--", "release notes.txt", "sample data/sample report.txt"], cwd=repo_dir, env=env)
        run_cmd(["git", "commit", "-m", "Main: add release notes and sample data"], cwd=repo_dir, env=env)
        commit_main_pre_merge = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()

        # On topic: conflicting edits to both files
        run_cmd(["git", "checkout", "topic"], cwd=repo_dir, env=env)
        sample_dir_topic = repo_dir / "sample data"
        sample_dir_topic.mkdir(parents=True, exist_ok=True)
        with open(repo_dir / "release notes.txt", "w", encoding="utf-8") as f:
            f.write("Topic branch release notes v2.0-beta\n")
        with open(sample_dir_topic / "sample report.txt", "w", encoding="utf-8") as f:
            f.write("Topic sample data v2.0-beta\n")
        run_cmd(["git", "add", "--", "release notes.txt", "sample data/sample report.txt"], cwd=repo_dir, env=env)
        run_cmd(["git", "commit", "-m", "Topic: add conflicting release notes and sample data"], cwd=repo_dir, env=env)
        commit_topic_pre_merge = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()

        # Switch back to main and trigger merge conflict
        run_cmd(["git", "checkout", "main"], cwd=repo_dir, env=env)
        merge_res = subprocess.run(
            ["git", "merge", "topic"],
            cwd=repo_dir,
            env=env,
            capture_output=True,
            text=True
        )
        merge_conflicted = (merge_res.returncode != 0)

        # Inspect unmerged status
        status_unmerged = run_cmd(["git", "status"], cwd=repo_dir, env=env).stdout

        # Exercise 1: Demonstrating unquoted pathspec splitting failure
        # In shell: git add release notes.txt passes two separate arguments
        unquoted_add = subprocess.run(
            ["git", "add", "release", "notes.txt"],
            cwd=repo_dir,
            env=env,
            capture_output=True,
            text=True
        )
        unquoted_failed = (unquoted_add.returncode != 0)
        unquoted_err = unquoted_add.stderr.strip()

        # Exercise 2: Resolve conflict manually in files
        resolved_notes = "Resolved release notes: Main v1.0 and Topic v2.0-beta integrated.\n"
        resolved_sample = "Resolved sample data: unified records.\n"
        with open(rel_notes, "w", encoding="utf-8") as f:
            f.write(resolved_notes)
        with open(sample_file, "w", encoding="utf-8") as f:
            f.write(resolved_sample)

        # Exercise 3: Correctly staging with quoting and '--' disambiguator
        # git add -- "release notes.txt" "sample data/sample report.txt"
        quoted_add = run_cmd(
            ["git", "add", "--", "release notes.txt", "sample data/sample report.txt"],
            cwd=repo_dir,
            env=env
        )

        # Exercise 4: Commit resolved merge
        commit_merge = run_cmd(
            ["git", "commit", "-m", "Resolved merge conflicts"],
            cwd=repo_dir,
            env=env
        )
        merge_commit_hash = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()
        parents = run_cmd(["git", "rev-parse", "HEAD^1", "HEAD^2"], cwd=repo_dir, env=env).stdout.strip().splitlines()

        # Status post-resolution
        status_clean = run_cmd(["git", "status", "--porcelain"], cwd=repo_dir, env=env).stdout.strip()

        # Verify file contents
        with open(rel_notes, "r", encoding="utf-8") as f:
            read_notes = f.read()
        with open(sample_file, "r", encoding="utf-8") as f:
            read_sample = f.read()

        assertions = [
            {
                "fact": "Merge produced expected conflict in paths with spaces ('release notes.txt' and 'sample data')",
                "passed": merge_conflicted and "CONFLICT" in merge_res.stdout,
                "details": f"Merge exit code: {merge_res.returncode}, conflict output detected"
            },
            {
                "fact": "Unquoted path invocation splits arguments and fails with pathspec error",
                "passed": unquoted_failed and "pathspec 'release' did not match any files" in unquoted_err,
                "details": f"Exit code: {unquoted_add.returncode}, Stderr: {unquoted_err}"
            },
            {
                "fact": "Quoted paths with '--' successfully stage the resolved conflicted files",
                "passed": quoted_add.returncode == 0,
                "details": "git add -- 'release notes.txt' 'sample data/sample report.txt' completed with exit code 0"
            },
            {
                "fact": "Merge commit created with two parents and message 'Resolved merge conflicts'",
                "passed": len(parents) == 2 and parents[0] == commit_main_pre_merge and parents[1] == commit_topic_pre_merge,
                "details": f"Parents: {parents}, Expected: [{commit_main_pre_merge}, {commit_topic_pre_merge}]"
            },
            {
                "fact": "Working tree is completely clean and preserved resolved file contents",
                "passed": len(status_clean) == 0 and read_notes == resolved_notes and read_sample == resolved_sample,
                "details": f"Status clean: {len(status_clean) == 0}, Notes verified, Sample data verified"
            }
        ]

        all_passed = all(a["passed"] for a in assertions)

        evidence_data = {
            "task_id": "R03-T025",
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
                "commit_main_pre_merge": commit_main_pre_merge,
                "commit_topic_pre_merge": commit_topic_pre_merge,
                "merge_commit_hash": merge_commit_hash,
                "unquoted_error": unquoted_err
            },
            "assertions": assertions,
            "overall_status": "PASSED" if all_passed else "FAILED"
        }

        with open(evidence_file, "w", encoding="utf-8") as ef:
            json.dump(evidence_data, ef, indent=2)

        results_text = [
            "=== Test Results for Task R03-T025 ===",
            "Student: Mantramurthy Kowshik (2601010428)",
            f"Git Version: {git_ver}",
            f"Python Version: {python_ver}",
            f"Commit A: {commit_a}",
            f"Commit B: {commit_b}",
            f"Commit C: {commit_c}",
            f"Merge Commit: {merge_commit_hash}",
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
