#!/usr/bin/env python3
"""
Automated verification script for Task R03-T032:
Before/after state diagram and transitions for Rebase vs Merge.

Student: Krrish Raj (2601010426)
Task: R03-T032
Repository: https://github.com/s-and-ai-ru-4/first-contributions
Target Guide: docs/additional-material/git_workflow_scenarios/rebase-vs-merge.md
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

        # Switch to branch topic and make a commit D
        run_cmd(["git", "switch", "topic"], cwd=repo_dir, env=env)
        topic_file = repo_dir / "topic.txt"
        topic_file.write_text("feature work\n")
        run_cmd(["git", "add", "topic.txt"], cwd=repo_dir, env=env)
        run_cmd(["git", "commit", "-m", "Commit D: topic feature work"], cwd=repo_dir, env=env)
        commit_d_pre = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()
        topic_parent_pre = run_cmd(["git", "rev-parse", "HEAD~1"], cwd=repo_dir, env=env).stdout.strip()

        # Before-rebase state capture
        pre_head_ref = run_cmd(["git", "symbolic-ref", "HEAD"], cwd=repo_dir, env=env).stdout.strip()
        pre_main_ref = run_cmd(["git", "rev-parse", "refs/heads/main"], cwd=repo_dir, env=env).stdout.strip()
        pre_status = run_cmd(["git", "status", "--porcelain"], cwd=repo_dir, env=env).stdout.strip()
        pre_files = sorted([f.name for f in repo_dir.iterdir() if not f.name.startswith(".git")])

        # Step 2: Execute git rebase main
        run_cmd(["git", "rebase", "main"], cwd=repo_dir, env=env)

        # After-rebase state capture
        commit_d_post = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()
        topic_parent_post = run_cmd(["git", "rev-parse", "HEAD~1"], cwd=repo_dir, env=env).stdout.strip()
        post_head_ref = run_cmd(["git", "symbolic-ref", "HEAD"], cwd=repo_dir, env=env).stdout.strip()
        post_main_ref = run_cmd(["git", "rev-parse", "refs/heads/main"], cwd=repo_dir, env=env).stdout.strip()
        post_status = run_cmd(["git", "status", "--porcelain"], cwd=repo_dir, env=env).stdout.strip()
        post_files = sorted([f.name for f in repo_dir.iterdir() if not f.name.startswith(".git")])

        # Meaningful assertions:
        assertions = []

        # 1. Topic parent transitioned from Commit B to Commit C
        fact1 = (topic_parent_pre == commit_b) and (topic_parent_post == commit_c)
        assertions.append({
            "fact": "Topic commit parent transitioned from Commit B to Commit C (main tip)",
            "passed": fact1,
            "details": f"Pre-rebase parent: {topic_parent_pre} (Commit B), Post-rebase parent: {topic_parent_post} (Commit C)"
        })
        assert fact1, "Assertion 1 failed: Topic parent ancestry not rebased on main"

        # 2. Rebase created a new commit SHA for topic work
        fact2 = (commit_d_post != commit_d_pre)
        assertions.append({
            "fact": "Rebase regenerated commit SHA dynamically for replayed commit",
            "passed": fact2,
            "details": f"Pre-rebase commit D: {commit_d_pre}, Post-rebase commit D': {commit_d_post}"
        })
        assert fact2, "Assertion 2 failed: Commit SHA did not change after rebase"

        # 3. Main branch reference remained unchanged at Commit C
        fact3 = (pre_main_ref == commit_c) and (post_main_ref == commit_c)
        assertions.append({
            "fact": "Main branch reference was unaffected by rebase",
            "passed": fact3,
            "details": f"Main ref before: {pre_main_ref}, after: {post_main_ref}"
        })
        assert fact3, "Assertion 3 failed: Main branch ref altered"

        # 4. Working tree received todo.txt from main without conflicts
        fact4 = (todo_file.exists() and todo_file.read_text() == "one\n" and
                 notes_file.read_text() == "alpha\nbeta\n" and
                 topic_file.read_text() == "feature work\n")
        assertions.append({
            "fact": "Working tree files correctly reflect combined main and topic contents",
            "passed": fact4,
            "details": f"Files present: {post_files}"
        })
        assert fact4, "Assertion 4 failed: Working tree content mismatch"

        # 5. Clean index after rebase
        fact5 = (post_status == "")
        assertions.append({
            "fact": "Index is clean with zero unresolved changes after rebase",
            "passed": fact5,
            "details": f"Status output length: {len(post_status)}"
        })
        assert fact5, "Assertion 5 failed: Unresolved status after rebase"

        # Compile evidence data
        evidence = {
            "task_id": "R03-T032",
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
            "repository_setup": {
                "author": "Course Student <student@example.invalid>",
                "commit_a": commit_a,
                "commit_b": commit_b,
                "commit_c": commit_c,
                "pre_rebase_topic_commit": commit_d_pre,
                "post_rebase_topic_commit": commit_d_post
            },
            "transitions": {
                "pre_head_ref": pre_head_ref,
                "post_head_ref": post_head_ref,
                "pre_parent": topic_parent_pre,
                "post_parent": topic_parent_post,
                "pre_files": pre_files,
                "post_files": post_files
            },
            "assertions": assertions,
            "status": "PASSED"
        }

        with open(evidence_file, "w") as f:
            json.dump(evidence, f, indent=2)

        # Generate human-readable results.txt
        results_lines = [
            "=== Task R03-T032 Verification Results ===",
            "Status: PASSED",
            f"Git Version: {git_ver}",
            f"Python Version: {python_ver}",
            "",
            "Assertions Verified:"
        ]
        for i, a in enumerate(assertions, 1):
            results_lines.append(f"[{'PASS' if a['passed'] else 'FAIL'}] Fact {i}: {a['fact']}")
            results_lines.append(f"  Details: {a['details']}")

        results_lines.append("\nState Transitions Confirmed:")
        results_lines.append(f"- HEAD Ref: {pre_head_ref} -> {post_head_ref}")
        results_lines.append(f"- Topic Parent: {commit_b[:8]} (Commit B) -> {commit_c[:8]} (Commit C)")
        results_lines.append(f"- Topic SHA: {commit_d_pre[:8]} -> {commit_d_post[:8]}")
        results_lines.append(f"- Main Tip: {commit_c[:8]} (Unchanged)")

        results_file.write_text("\n".join(results_lines) + "\n")
        print("\n".join(results_lines))
        return 0


if __name__ == "__main__":
    sys.exit(main())
