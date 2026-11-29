#!/usr/bin/env python3
"""
Automated verification script for Task R03-T029:
Precondition checklist, minimal setup, and state assertions for .gitignore.

Student: Krrish Raj (2601010426)
Task: R03-T029
Repository: https://github.com/s-and-ai-ru-4/first-contributions
Target Guide: docs/additional-material/git_workflow_scenarios/creating-a-gitignore-file.md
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
        env["GIT_AUTHOR_NAME"] = "Course Student"
        env["GIT_AUTHOR_EMAIL"] = "student@example.invalid"
        env["GIT_COMMITTER_NAME"] = "Course Student"
        env["GIT_COMMITTER_EMAIL"] = "student@example.invalid"
        # Isolate global config so user's real ~/.gitconfig is never modified
        env["GIT_CONFIG_GLOBAL"] = str(temp_global_config)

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

        # Commit C: adds todo.txt with "one\n" on main and accidentally committed debug.log
        todo_file = repo_dir / "todo.txt"
        todo_file.write_text("one\n")
        debug_log = repo_dir / "debug.log"
        debug_log.write_text("accidental log output\n")
        run_cmd(["git", "add", "todo.txt", "debug.log"], cwd=repo_dir, env=env)
        run_cmd(["git", "commit", "-m", "Commit C: adds todo.txt and debug.log"], cwd=repo_dir, env=env)
        commit_c = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()

        # Step 2: Verify Preconditions
        inside_wt = run_cmd(["git", "rev-parse", "--is-inside-work-tree"], cwd=repo_dir, env=env).stdout.strip()
        current_branch = run_cmd(["git", "branch", "--show-current"], cwd=repo_dir, env=env).stdout.strip()
        tracked_before = run_cmd(["git", "ls-files", "debug.log"], cwd=repo_dir, env=env).stdout.strip()

        # Step 3: Implement .gitignore workflow
        gitignore_file = repo_dir / ".gitignore"
        gitignore_file.write_text("*.log\nnode_modules/\n.env\n")
        run_cmd(["git", "add", ".gitignore"], cwd=repo_dir, env=env)

        # Untrack debug.log using git rm --cached
        run_cmd(["git", "rm", "--cached", "debug.log"], cwd=repo_dir, env=env)
        run_cmd(["git", "commit", "-m", "chore: untrack debug.log and configure .gitignore"], cwd=repo_dir, env=env)
        commit_d = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()

        # Create new ignored files in working directory
        new_log = repo_dir / "app.log"
        new_log.write_text("runtime log\n")
        env_file = repo_dir / ".env"
        env_file.write_text("SECRET=123\n")

        # Check git status - ignored files should NOT appear in untracked list
        status_porcelain = run_cmd(["git", "status", "--porcelain"], cwd=repo_dir, env=env).stdout.strip()
        tracked_after = run_cmd(["git", "ls-files", "debug.log"], cwd=repo_dir, env=env).stdout.strip()
        tracked_new_log = run_cmd(["git", "ls-files", "app.log"], cwd=repo_dir, env=env).stdout.strip()

        # Configure local excludesfile without touching global user environment
        local_excludes = Path(tmpdir) / ".gitignore_custom"
        local_excludes.write_text("*.tmp\n")
        run_cmd(["git", "config", "core.excludesfile", str(local_excludes)], cwd=repo_dir, env=env)
        local_cfg = run_cmd(["git", "config", "--get", "core.excludesfile"], cwd=repo_dir, env=env).stdout.strip()

        assertions = []

        # 1. debug.log untracked from index while remaining intact in working tree
        fact1 = (tracked_after == "" and debug_log.exists() and debug_log.read_text() == "accidental log output\n")
        assertions.append({
            "fact": "Cached file untracked from Git index while preserving working tree copy",
            "passed": fact1,
            "details": f"Index tracking: '{tracked_after}', File exists: {debug_log.exists()}"
        })
        assert fact1, "Assertion 1 failed: debug.log not untracked or deleted from working tree"

        # 2. Ignored files do not show up in git status
        fact2 = ("app.log" not in status_porcelain and ".env" not in status_porcelain)
        assertions.append({
            "fact": "Files matching .gitignore patterns are omitted from untracked status",
            "passed": fact2,
            "details": f"Status output: '{status_porcelain}'"
        })
        assert fact2, "Assertion 2 failed: Ignored files appeared in status"

        # 3. Preconditions held valid
        fact3 = (inside_wt == "true" and current_branch == "main" and tracked_before == "debug.log")
        assertions.append({
            "fact": "All repository preconditions verified and asserted explicitly",
            "passed": fact3,
            "details": f"WorkTree: {inside_wt}, Branch: {current_branch}, Pre-tracked: {tracked_before}"
        })
        assert fact3, "Assertion 3 failed: Precondition assertion mismatch"

        # 4. User's global config was isolated and unpolluted
        real_global = run_cmd(["git", "config", "--global", "--get", "core.excludesfile"], cwd=repo_dir, env=env, check=False)
        fact4 = (real_global.returncode != 0 or real_global.stdout.strip() == "")
        assertions.append({
            "fact": "Excludes configuration maintained locally; user global config left untouched",
            "passed": fact4,
            "details": f"Local config: {local_cfg}, Global isolated: {fact4}"
        })
        assert fact4, "Assertion 4 failed: Global git config was contaminated"

        # 5. Topic branch pointer intact at Commit B
        topic_ref = run_cmd(["git", "rev-parse", "refs/heads/topic"], cwd=repo_dir, env=env).stdout.strip()
        fact5 = (topic_ref == commit_b)
        assertions.append({
            "fact": "Topic branch remained untouched pointing at Commit B",
            "passed": fact5,
            "details": f"Expected: {commit_b}, Actual: {topic_ref}"
        })
        assert fact5, "Assertion 5 failed: Topic branch altered"

        evidence = {
            "task_id": "R03-T029",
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
            "preconditions": {
                "inside_work_tree": inside_wt,
                "current_branch": current_branch,
                "tracked_before": tracked_before
            },
            "post_actions": {
                "tracked_after": tracked_after,
                "status_clean": (status_porcelain == ""),
                "local_excludes": local_cfg
            },
            "assertions": assertions,
            "status": "PASSED"
        }

        with open(evidence_file, "w") as f:
            json.dump(evidence, f, indent=2)

        results_lines = [
            "=== Task R03-T029 Verification Results ===",
            "Status: PASSED",
            f"Git Version: {git_ver}",
            f"Python Version: {python_ver}",
            "",
            "Assertions Verified:"
        ]
        for i, a in enumerate(assertions, 1):
            results_lines.append(f"[{'PASS' if a['passed'] else 'FAIL'}] Fact {i}: {a['fact']}")
            results_lines.append(f"  Details: {a['details']}")

        results_lines.append("\nPreconditions & Exclusions Verified:")
        results_lines.append(f"- Work Tree: {inside_wt}")
        results_lines.append(f"- Untracked via --cached: {tracked_after == ''}")
        results_lines.append(f"- Status Cleanliness: {status_porcelain == ''}")

        results_file.write_text("\n".join(results_lines) + "\n")
        print("\n".join(results_lines))
        return 0


if __name__ == "__main__":
    sys.exit(main())
