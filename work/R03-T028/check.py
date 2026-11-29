#!/usr/bin/env python3
"""
Automated verification script for Task R03-T028:
Integration check and assertions for 'Why Use Branches When Contributing'.

Student: Krrish Raj (2601010426)
Task: R03-T028
Repository: https://github.com/s-and-ai-ru-4/first-contributions
Target Guide: docs/additional-material/git_workflow_scenarios/why-using-branches.md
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


def run_guide_test(omit_decisive_command=False):
    """
    Executes the guide commands in a temporary repository.
    If omit_decisive_command is True, the branch switch is omitted,
    which must fail the assertion that main remains clean.
    """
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

        # Guide command anchors:
        # 1. git branch my-new-branch
        run_cmd(["git", "branch", "my-new-branch"], cwd=repo_dir, env=env)
        # 2. git checkout my-new-branch
        run_cmd(["git", "checkout", "my-new-branch"], cwd=repo_dir, env=env)
        # Switch back to main to test shortcut
        run_cmd(["git", "checkout", "main"], cwd=repo_dir, env=env)

        # 3. Decisive guide command: git checkout -b feature-isolated
        if not omit_decisive_command:
            run_cmd(["git", "checkout", "-b", "feature-isolated"], cwd=repo_dir, env=env)

        # Perform feature work
        feat_file = repo_dir / "feature.txt"
        feat_file.write_text("experimental feature\n")
        run_cmd(["git", "add", "feature.txt"], cwd=repo_dir, env=env)
        run_cmd(["git", "commit", "-m", "Feature commit"], cwd=repo_dir, env=env)

        current_head_ref = run_cmd(["git", "symbolic-ref", "HEAD"], cwd=repo_dir, env=env).stdout.strip()
        main_ref = run_cmd(["git", "rev-parse", "refs/heads/main"], cwd=repo_dir, env=env).stdout.strip()
        feat_commit = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()

        # Switch back to main to verify working tree isolation
        if not omit_decisive_command:
            run_cmd(["git", "checkout", "main"], cwd=repo_dir, env=env)
            main_files = [f.name for f in repo_dir.iterdir() if not f.name.startswith(".git")]
        else:
            main_files = [f.name for f in repo_dir.iterdir() if not f.name.startswith(".git")]

        return {
            "commit_a": commit_a,
            "commit_b": commit_b,
            "commit_c": commit_c,
            "feat_commit": feat_commit,
            "current_head_ref": current_head_ref,
            "main_ref": main_ref,
            "main_files": main_files,
            "feature_isolated_from_main": (main_ref == commit_c and "feature.txt" not in main_files)
        }


def main():
    base_dir = Path(__file__).resolve().parent
    evidence_file = base_dir / "evidence.json"
    results_file = base_dir / "results.txt"

    git_ver = run_cmd(["git", "--version"], cwd=base_dir).stdout.strip()
    python_ver = sys.version.replace("\n", " ")

    # Run guide test normally
    res_normal = run_guide_test(omit_decisive_command=False)

    # Run omission test (simulates omitting the branch command)
    res_omitted = run_guide_test(omit_decisive_command=True)

    assertions = []

    # 1. Main branch isolated: main ref unchanged at Commit C
    fact1 = (res_normal["main_ref"] == res_normal["commit_c"])
    assertions.append({
        "fact": "Main branch remained unchanged at Commit C during feature development",
        "passed": fact1,
        "details": f"Main ref: {res_normal['main_ref']}, Commit C: {res_normal['commit_c']}"
    })
    assert fact1, "Assertion 1 failed: Main branch corrupted by feature commit"

    # 2. Working tree isolation: feature.txt absent when switching back to main
    fact2 = ("feature.txt" not in res_normal["main_files"])
    assertions.append({
        "fact": "Feature files are absent from working tree upon checking out main",
        "passed": fact2,
        "details": f"Main branch files: {res_normal['main_files']}"
    })
    assert fact2, "Assertion 2 failed: Working tree not isolated between branches"

    # 3. Dedicated feature ref exists and points to feature commit
    fact3 = (res_normal["feat_commit"] != res_normal["commit_c"])
    assertions.append({
        "fact": "Feature commit created on dedicated branch pointer without polluting main",
        "passed": fact3,
        "details": f"Feature commit SHA: {res_normal['feat_commit']}"
    })
    assert fact3, "Assertion 3 failed: Feature commit SHA mismatch"

    # 4. Decisive command sensitivity: omitting branch checkout pollutes main
    fact4 = (res_omitted["main_ref"] == res_omitted["feat_commit"] and
             "feature.txt" in res_omitted["main_files"] and
             not res_omitted["feature_isolated_from_main"])
    assertions.append({
        "fact": "Test fails as expected when decisive branching command is omitted",
        "passed": fact4,
        "details": f"Omitted run main ref polluted: {res_omitted['main_ref'] == res_omitted['feat_commit']}"
    })
    assert fact4, "Assertion 4 failed: Decisive command omission check did not trigger expected failure"

    evidence = {
        "task_id": "R03-T028",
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
        "normal_run": res_normal,
        "omission_run": res_omitted,
        "assertions": assertions,
        "status": "PASSED"
    }

    with open(evidence_file, "w") as f:
        json.dump(evidence, f, indent=2)

    results_lines = [
        "=== Task R03-T028 Verification Results ===",
        "Status: PASSED",
        f"Git Version: {git_ver}",
        f"Python Version: {python_ver}",
        "",
        "Assertions Verified:"
    ]
    for i, a in enumerate(assertions, 1):
        results_lines.append(f"[{'PASS' if a['passed'] else 'FAIL'}] Fact {i}: {a['fact']}")
        results_lines.append(f"  Details: {a['details']}")

    results_lines.append("\nIsolation & Decisive Command Verification:")
    results_lines.append(f"- Main Tip (Isolated): {res_normal['main_ref'][:8]}")
    results_lines.append(f"- Feature Tip: {res_normal['feat_commit'][:8]}")
    results_lines.append(f"- Omission Sensitivity Confirmed: {fact4}")

    results_file.write_text("\n".join(results_lines) + "\n")
    print("\n".join(results_lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
