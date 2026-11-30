#!/usr/bin/env python3
"""
Verification check for Task R03-T036:
Compare two ways to reach the state: stashing a file
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile


def run_git(args, cwd, env=None, check=True):
    full_env = os.environ.copy()
    if env:
        full_env.update(env)
    res = subprocess.run(
        ["git"] + args,
        cwd=cwd,
        env=full_env,
        capture_output=True,
        text=True,
        check=check,
    )
    return res


def setup_standard_fixture(tmpdir, env):
    run_git(["init", "-b", "main"], cwd=tmpdir, env=env)

    # Commit A: creates notes.txt with "alpha\n"
    notes_path = os.path.join(tmpdir, "notes.txt")
    with open(notes_path, "w", encoding="utf-8") as f:
        f.write("alpha\n")
    run_git(["add", "notes.txt"], cwd=tmpdir, env=env)
    run_git(["commit", "-m", "Commit A: create notes.txt"], cwd=tmpdir, env=env)
    commit_a = run_git(["rev-parse", "HEAD"], cwd=tmpdir).stdout.strip()

    # Commit B: appends "beta\n"
    with open(notes_path, "a", encoding="utf-8") as f:
        f.write("beta\n")
    run_git(["add", "notes.txt"], cwd=tmpdir, env=env)
    run_git(["commit", "-m", "Commit B: append beta to notes.txt"], cwd=tmpdir, env=env)
    commit_b = run_git(["rev-parse", "HEAD"], cwd=tmpdir).stdout.strip()

    # Create branch topic at B
    run_git(["branch", "topic", commit_b], cwd=tmpdir, env=env)

    # Commit C: adds todo.txt with "one\n" on main
    todo_path = os.path.join(tmpdir, "todo.txt")
    with open(todo_path, "w", encoding="utf-8") as f:
        f.write("one\n")
    run_git(["add", "todo.txt"], cwd=tmpdir, env=env)
    run_git(["commit", "-m", "Commit C: add todo.txt"], cwd=tmpdir, env=env)
    commit_c = run_git(["rev-parse", "HEAD"], cwd=tmpdir).stdout.strip()

    return commit_a, commit_b, commit_c


def main():
    print("[*] Running verification check for R03-T036...")
    dir_stash = tempfile.mkdtemp(prefix="r03_t036_stash_")
    dir_commit = tempfile.mkdtemp(prefix="r03_t036_commit_")

    report_data = {
        "task_id": "R03-T036",
        "tool_versions": {},
        "inputs": {},
        "assertions": [],
        "passed": False,
    }

    try:
        git_ver = subprocess.run(["git", "--version"], capture_output=True, text=True, check=True).stdout.strip()
        py_ver = sys.version.split()[0]
        report_data["tool_versions"] = {"git": git_ver, "python": py_ver}

        env = {
            "GIT_AUTHOR_NAME": "Course Student",
            "GIT_AUTHOR_EMAIL": "student@example.invalid",
            "GIT_COMMITTER_NAME": "Course Student",
            "GIT_COMMITTER_EMAIL": "student@example.invalid",
        }

        # Setup identical fixtures
        stash_a, stash_b, stash_c = setup_standard_fixture(dir_stash, env)
        commit_a, commit_b, commit_c = setup_standard_fixture(dir_commit, env)

        report_data["inputs"] = {
            "fixture_stash": {"a": stash_a, "b": stash_b, "c": stash_c},
            "fixture_commit": {"a": commit_a, "b": commit_b, "c": commit_c},
        }

        # --- Workflow 1: git stash on topic ---
        run_git(["checkout", "topic"], cwd=dir_stash, env=env)
        notes_stash = os.path.join(dir_stash, "notes.txt")
        with open(notes_stash, "a", encoding="utf-8") as f:
            f.write("uncommitted work for stash\n")

        # Stash the changes
        run_git(["stash", "push", "-m", "WIP on topic"], cwd=dir_stash, env=env)

        status_stash = run_git(["status", "--porcelain"], cwd=dir_stash, env=env).stdout.strip()
        topic_head_stash = run_git(["rev-parse", "HEAD"], cwd=dir_stash, env=env).stdout.strip()
        stash_ref = run_git(["rev-parse", "--verify", "refs/stash"], cwd=dir_stash, env=env).stdout.strip()

        # Assertion 1: In stash workflow, branch ref is UNCHANGED (still commit B)
        assert_1 = (topic_head_stash == stash_b) and (status_stash == "")
        report_data["assertions"].append({
            "name": "stash_branch_ref_unchanged",
            "description": "git stash leaves branch ref unchanged and working tree clean",
            "expected_head": stash_b,
            "actual_head": topic_head_stash,
            "clean_status": status_stash == "",
            "passed": assert_1,
        })
        assert assert_1, f"Stash branch ref unexpected: {topic_head_stash} vs {stash_b}"

        # Assertion 2: In stash workflow, refs/stash exists
        assert_2 = bool(stash_ref)
        report_data["assertions"].append({
            "name": "stash_ref_created",
            "description": "refs/stash exists and points to stashed commit object",
            "stash_ref_sha": stash_ref,
            "passed": assert_2,
        })
        assert assert_2, "refs/stash was not created!"

        # --- Workflow 2: temporary WIP commit on topic ---
        run_git(["checkout", "topic"], cwd=dir_commit, env=env)
        notes_commit = os.path.join(dir_commit, "notes.txt")
        with open(notes_commit, "a", encoding="utf-8") as f:
            f.write("uncommitted work for commit\n")

        # Commit the changes
        run_git(["add", "notes.txt"], cwd=dir_commit, env=env)
        run_git(["commit", "-m", "WIP: save state"], cwd=dir_commit, env=env)

        status_commit = run_git(["status", "--porcelain"], cwd=dir_commit, env=env).stdout.strip()
        topic_head_commit = run_git(["rev-parse", "HEAD"], cwd=dir_commit, env=env).stdout.strip()
        commit_stash_check = run_git(["rev-parse", "--verify", "refs/stash"], cwd=dir_commit, env=env, check=False)

        # Assertion 3: In commit workflow, branch ref ADVANCES and refs/stash does NOT exist
        assert_3 = (topic_head_commit != commit_b) and (status_commit == "") and (commit_stash_check.returncode != 0)
        report_data["assertions"].append({
            "name": "commit_workflow_advances_ref",
            "description": "Temporary commit advances branch ref and leaves refs/stash untouched",
            "initial_head": commit_b,
            "advanced_head": topic_head_commit,
            "no_stash_ref": commit_stash_check.returncode != 0,
            "passed": assert_3,
        })
        assert assert_3, "Temporary commit workflow assertion failed!"

        report_data["passed"] = True
        print("[+] All assertions for R03-T036 passed successfully!")

    finally:
        shutil.rmtree(dir_stash, ignore_errors=True)
        shutil.rmtree(dir_commit, ignore_errors=True)

    work_dir = os.path.dirname(os.path.abspath(__file__))
    report_file = os.path.join(work_dir, "report.json")
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2)
    print(f"[+] Report written to {report_file}")

    if not report_data["passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
