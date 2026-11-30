#!/usr/bin/env python3
"""
Verification check for Task R03-T037:
Explain a real command failure: keeping your fork synced with this repository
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


def main():
    print("[*] Running verification check for R03-T037...")
    tmp_work = tempfile.mkdtemp(prefix="r03_t037_work_")
    tmp_bare = tempfile.mkdtemp(prefix="r03_t037_bare_")

    report_data = {
        "task_id": "R03-T037",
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

        # Initialize bare repository to act as upstream
        run_git(["init", "--bare"], cwd=tmp_bare, env=env)
        bare_url = f"file://{tmp_bare}"

        # Initialize temporary working repository
        run_git(["init", "-b", "main"], cwd=tmp_work, env=env)

        # Commit A: creates notes.txt with "alpha\n"
        notes_path = os.path.join(tmp_work, "notes.txt")
        with open(notes_path, "w", encoding="utf-8") as f:
            f.write("alpha\n")
        run_git(["add", "notes.txt"], cwd=tmp_work, env=env)
        run_git(["commit", "-m", "Commit A: create notes.txt"], cwd=tmp_work, env=env)
        commit_a = run_git(["rev-parse", "HEAD"], cwd=tmp_work).stdout.strip()

        # Commit B: appends "beta\n"
        with open(notes_path, "a", encoding="utf-8") as f:
            f.write("beta\n")
        run_git(["add", "notes.txt"], cwd=tmp_work, env=env)
        run_git(["commit", "-m", "Commit B: append beta to notes.txt"], cwd=tmp_work, env=env)
        commit_b = run_git(["rev-parse", "HEAD"], cwd=tmp_work).stdout.strip()

        # Create branch topic at B
        run_git(["branch", "topic", commit_b], cwd=tmp_work, env=env)

        # Commit C: adds todo.txt with "one\n" on main
        todo_path = os.path.join(tmp_work, "todo.txt")
        with open(todo_path, "w", encoding="utf-8") as f:
            f.write("one\n")
        run_git(["add", "todo.txt"], cwd=tmp_work, env=env)
        run_git(["commit", "-m", "Commit C: add todo.txt"], cwd=tmp_work, env=env)
        commit_c = run_git(["rev-parse", "HEAD"], cwd=tmp_work).stdout.strip()

        # Initial upstream setup
        run_git(["remote", "add", "upstream", bare_url], cwd=tmp_work, env=env)

        report_data["inputs"] = {
            "commit_a": commit_a,
            "commit_b": commit_b,
            "commit_c": commit_c,
            "initial_upstream_url": bare_url,
        }

        # Step 1: Trigger failure by repeating 'git remote add upstream'
        attempt = run_git(
            ["remote", "add", "upstream", "https://github.com/firstcontributions/first-contributions.git"],
            cwd=tmp_work,
            env=env,
            check=False,
        )

        # Assertion 1: Violated precondition produces non-zero exit code
        assert_1 = (attempt.returncode != 0) and ("already exists" in attempt.stderr.lower() or "error" in attempt.stderr.lower())
        report_data["assertions"].append({
            "name": "duplicate_remote_fails",
            "description": "Executing 'git remote add upstream' when upstream exists exits non-zero",
            "expected_returncode": "non-zero",
            "actual_returncode": attempt.returncode,
            "stderr_diagnostic": attempt.stderr.strip(),
            "passed": assert_1,
        })
        assert assert_1, f"Expected nonzero exit on duplicate remote add, got code {attempt.returncode}"

        # Step 2: Apply minimal correction: git remote set-url upstream <new_url>
        target_url = "https://github.com/firstcontributions/first-contributions.git"
        res_fix = run_git(["remote", "set-url", "upstream", target_url], cwd=tmp_work, env=env, check=True)
        current_url = run_git(["remote", "get-url", "upstream"], cwd=tmp_work, env=env).stdout.strip()

        # Assertion 2: Minimal correction cleanly updates upstream remote URL
        assert_2 = (res_fix.returncode == 0) and (current_url == target_url)
        report_data["assertions"].append({
            "name": "correction_succeeds",
            "description": "'git remote set-url upstream <url>' updates remote successfully",
            "expected_url": target_url,
            "actual_url": current_url,
            "passed": assert_2,
        })
        assert assert_2, f"Correction failed! Expected URL {target_url}, got {current_url}"

        # Assertion 3: Local refs (main, topic) remained completely unaffected
        main_ref = run_git(["rev-parse", "refs/heads/main"], cwd=tmp_work).stdout.strip()
        topic_ref = run_git(["rev-parse", "refs/heads/topic"], cwd=tmp_work).stdout.strip()
        assert_3 = (main_ref == commit_c) and (topic_ref == commit_b)
        report_data["assertions"].append({
            "name": "refs_unaffected",
            "description": "refs/heads/main and refs/heads/topic remained intact through failure and repair",
            "main_ref": main_ref,
            "topic_ref": topic_ref,
            "passed": assert_3,
        })
        assert assert_3, "Branch refs were corrupted during remote operation!"

        report_data["passed"] = True
        print("[+] All assertions for R03-T037 passed successfully!")

    finally:
        shutil.rmtree(tmp_work, ignore_errors=True)
        shutil.rmtree(tmp_bare, ignore_errors=True)

    work_dir = os.path.dirname(os.path.abspath(__file__))
    report_file = os.path.join(work_dir, "report.json")
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2)
    print(f"[+] Report written to {report_file}")

    if not report_data["passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
