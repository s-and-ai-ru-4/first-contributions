#!/usr/bin/env python3
"""
Verification check for Task R03-T035:
Handle paths and quoting accurately: delete branch locally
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
    print("[*] Running verification check for R03-T035...")
    tmpdir = tempfile.mkdtemp(prefix="r03_t035_")
    report_data = {
        "task_id": "R03-T035",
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

        # Add files with spaces and directories: "release notes.txt" and directory "sample data"
        rel_notes = os.path.join(tmpdir, "release notes.txt")
        with open(rel_notes, "w", encoding="utf-8") as f:
            f.write("v1.0 release notes with space in filename\n")

        sample_dir = os.path.join(tmpdir, "sample data")
        os.makedirs(sample_dir, exist_ok=True)
        sample_file = os.path.join(sample_dir, "data file.csv")
        with open(sample_file, "w", encoding="utf-8") as f:
            f.write("id,value\n1,alpha\n")

        run_git(["add", "release notes.txt", "sample data/"], cwd=tmpdir, env=env)
        run_git(["commit", "-m", "Add release notes.txt and sample data/"], cwd=tmpdir, env=env)
        commit_d = run_git(["rev-parse", "HEAD"], cwd=tmpdir).stdout.strip()

        report_data["inputs"] = {
            "commit_a": commit_a,
            "commit_b": commit_b,
            "commit_c": commit_c,
            "commit_d": commit_d,
            "branch_topic_commit": commit_b,
            "paths_with_spaces": ["release notes.txt", "sample data/data file.csv"],
        }

        # Step 1: Add a commit to topic so it is unmerged relative to main
        run_git(["checkout", "topic"], cwd=tmpdir, env=env)
        topic_work = os.path.join(tmpdir, "topic_work.txt")
        with open(topic_work, "w", encoding="utf-8") as f:
            f.write("topic work unmerged\n")
        run_git(["add", "topic_work.txt"], cwd=tmpdir, env=env)
        run_git(["commit", "-m", "Unmerged work on topic"], cwd=tmpdir, env=env)
        unmerged_commit = run_git(["rev-parse", "HEAD"], cwd=tmpdir).stdout.strip()

        run_git(["checkout", "main"], cwd=tmpdir, env=env)

        # Assertion 1: Protected delete (git branch -d) fails on unmerged branch
        res_d = run_git(["branch", "-d", "topic"], cwd=tmpdir, env=env, check=False)
        assert_1 = (res_d.returncode != 0) and ("not fully merged" in res_d.stderr.lower() or "not merged" in res_d.stderr.lower() or "error" in res_d.stderr.lower())
        report_data["assertions"].append({
            "name": "protected_delete_fails_on_unmerged",
            "description": "git branch -d topic returns non-zero when branch is unmerged",
            "expected_returncode": "non-zero",
            "actual_returncode": res_d.returncode,
            "passed": assert_1,
        })
        assert assert_1, f"Expected git branch -d topic to fail, but got returncode {res_d.returncode}"

        # Assertion 2: Force delete (git branch -D topic) succeeds
        res_D = run_git(["branch", "-D", "topic"], cwd=tmpdir, env=env, check=True)
        topic_ref_check = run_git(["rev-parse", "--verify", "refs/heads/topic"], cwd=tmpdir, env=env, check=False)
        assert_2 = (topic_ref_check.returncode != 0)
        report_data["assertions"].append({
            "name": "force_delete_removes_ref",
            "description": "git branch -D topic removes refs/heads/topic successfully",
            "expected": "ref not found (returncode != 0)",
            "actual": f"returncode {topic_ref_check.returncode}",
            "passed": assert_2,
        })
        assert assert_2, "Topic branch ref still exists after git branch -D!"

        # Assertion 3: Files and directory with spaces remain completely intact
        rel_notes_exists = os.path.exists(rel_notes) and (open(rel_notes).read() == "v1.0 release notes with space in filename\n")
        sample_file_exists = os.path.exists(sample_file) and (open(sample_file).read() == "id,value\n1,alpha\n")
        tree_check = run_git(["ls-tree", "-r", "--name-only", "HEAD"], cwd=tmpdir, env=env).stdout.splitlines()
        assert_3 = rel_notes_exists and sample_file_exists and ("release notes.txt" in tree_check) and ("sample data/data file.csv" in tree_check)
        report_data["assertions"].append({
            "name": "paths_with_spaces_preserved",
            "description": "'release notes.txt' and 'sample data/' remain intact in working tree and index",
            "expected": True,
            "actual": assert_3,
            "passed": assert_3,
        })
        assert assert_3, "Paths with spaces were corrupted or lost!"

        report_data["passed"] = True
        print("[+] All assertions for R03-T035 passed successfully!")

    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    work_dir = os.path.dirname(os.path.abspath(__file__))
    report_file = os.path.join(work_dir, "report.json")
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2)
    print(f"[+] Report written to {report_file}")

    if not report_data["passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
