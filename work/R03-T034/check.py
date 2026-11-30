#!/usr/bin/env python3
"""
Verification check for Task R03-T034:
Clarify branch and remote behavior: creating a gitignore file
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
    print("[*] Running verification check for R03-T034...")
    tmpdir = tempfile.mkdtemp(prefix="r03_t034_")
    report_data = {
        "task_id": "R03-T034",
        "tool_versions": {},
        "inputs": {},
        "assertions": [],
        "passed": False,
    }

    try:
        # Collect tool versions
        git_ver = subprocess.run(["git", "--version"], capture_output=True, text=True, check=True).stdout.strip()
        py_ver = sys.version.split()[0]
        report_data["tool_versions"] = {"git": git_ver, "python": py_ver}

        env = {
            "GIT_AUTHOR_NAME": "Course Student",
            "GIT_AUTHOR_EMAIL": "student@example.invalid",
            "GIT_COMMITTER_NAME": "Course Student",
            "GIT_COMMITTER_EMAIL": "student@example.invalid",
        }

        # Initialize temporary repository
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
        main_ref_before = run_git(["rev-parse", "refs/heads/main"], cwd=tmpdir).stdout.strip()

        report_data["inputs"] = {
            "commit_a": commit_a,
            "commit_b": commit_b,
            "commit_c": commit_c,
            "topic_initial": commit_b,
            "main_initial": main_ref_before,
        }

        # Switch to topic branch
        run_git(["checkout", "topic"], cwd=tmpdir, env=env)
        topic_ref_before = run_git(["rev-parse", "refs/heads/topic"], cwd=tmpdir).stdout.strip()

        # Execute guide commands: untrack notes.txt and add .gitignore on topic
        run_git(["rm", "--cached", "notes.txt"], cwd=tmpdir, env=env)
        gitignore_path = os.path.join(tmpdir, ".gitignore")
        with open(gitignore_path, "w", encoding="utf-8") as f:
            f.write("notes.txt\n")
        run_git(["add", ".gitignore"], cwd=tmpdir, env=env)
        run_git(["commit", "-m", "Untrack notes.txt and add .gitignore on topic"], cwd=tmpdir, env=env)
        topic_ref_after = run_git(["rev-parse", "refs/heads/topic"], cwd=tmpdir).stdout.strip()
        main_ref_after = run_git(["rev-parse", "refs/heads/main"], cwd=tmpdir).stdout.strip()

        # Check ls-tree on topic and main
        topic_ls = run_git(["ls-tree", "-r", "--name-only", "topic"], cwd=tmpdir).stdout.splitlines()
        main_ls = run_git(["ls-tree", "-r", "--name-only", "main"], cwd=tmpdir).stdout.splitlines()

        # Assertion 1: Topic ref changed dynamically
        assert_1 = topic_ref_after != topic_ref_before
        report_data["assertions"].append({
            "name": "topic_ref_changed",
            "description": "refs/heads/topic advanced to a new commit",
            "expected": f"!= {topic_ref_before}",
            "actual": topic_ref_after,
            "passed": assert_1,
        })
        assert assert_1, "Topic branch ref did not change!"

        # Assertion 2: Main ref stayed fixed at commit C
        assert_2 = (main_ref_after == main_ref_before == commit_c)
        report_data["assertions"].append({
            "name": "main_ref_fixed",
            "description": "refs/heads/main remained fixed at Commit C",
            "expected": commit_c,
            "actual": main_ref_after,
            "passed": assert_2,
        })
        assert assert_2, f"Main branch ref changed! Expected {commit_c}, got {main_ref_after}"

        # Assertion 3: notes.txt untracked in topic tree but tracked in main tree
        assert_3 = ("notes.txt" not in topic_ls) and ("notes.txt" in main_ls) and ("todo.txt" in main_ls)
        report_data["assertions"].append({
            "name": "tree_isolation",
            "description": "notes.txt is removed from topic tree but remains tracked on main tree",
            "expected": {"in_topic": False, "in_main": True},
            "actual": {"in_topic": "notes.txt" in topic_ls, "in_main": "notes.txt" in main_ls},
            "passed": assert_3,
        })
        assert assert_3, "Branch tree isolation failed!"

        report_data["passed"] = True
        print("[+] All assertions passed successfully!")

    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    # Save report
    work_dir = os.path.dirname(os.path.abspath(__file__))
    report_file = os.path.join(work_dir, "report.json")
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2)
    print(f"[+] Report written to {report_file}")

    if not report_data["passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
