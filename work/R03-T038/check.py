#!/usr/bin/env python3
"""
Verification check for Task R03-T038:
Make the guide executable as a test: installing git arch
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
    print("[*] Running verification check for R03-T038...")
    tmpdir = tempfile.mkdtemp(prefix="r03_t038_")
    fake_home = os.path.join(tmpdir, "home")
    repo_dir = os.path.join(tmpdir, "repo")
    os.makedirs(fake_home, exist_ok=True)
    os.makedirs(repo_dir, exist_ok=True)

    report_data = {
        "task_id": "R03-T038",
        "tool_versions": {},
        "inputs": {},
        "assertions": [],
        "passed": False,
    }

    try:
        git_ver = subprocess.run(["git", "--version"], capture_output=True, text=True, check=True).stdout.strip()
        py_ver = sys.version.split()[0]
        report_data["tool_versions"] = {"git": git_ver, "python": py_ver}

        env = os.environ.copy()
        env["HOME"] = fake_home
        for var in ["GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL"]:
            env.pop(var, None)

        # Step 1: Execute command sequence from guide
        # Command anchor 1: git version
        res_ver = run_git(["--version"], cwd=repo_dir, env=env)
        assert_1 = (res_ver.returncode == 0) and ("git version" in res_ver.stdout.lower())
        report_data["assertions"].append({
            "name": "git_version_check",
            "description": "git --version returns code 0 and valid version banner",
            "output": res_ver.stdout.strip(),
            "passed": assert_1,
        })
        assert assert_1, f"git --version check failed: {res_ver.stderr}"

        # Command anchor 2 & 3: git config --global user.name and user.email
        author_name = "Course Student"
        author_email = "student@example.invalid"
        run_git(["config", "--global", "user.name", author_name], cwd=repo_dir, env=env)
        run_git(["config", "--global", "user.email", author_email], cwd=repo_dir, env=env)

        cfg_name = run_git(["config", "--global", "user.name"], cwd=repo_dir, env=env).stdout.strip()
        cfg_email = run_git(["config", "--global", "user.email"], cwd=repo_dir, env=env).stdout.strip()

        assert_2 = (cfg_name == author_name) and (cfg_email == author_email)
        report_data["assertions"].append({
            "name": "global_config_set",
            "description": "user.name and user.email persisted in global configuration (~/.gitconfig)",
            "expected": {"user.name": author_name, "user.email": author_email},
            "actual": {"user.name": cfg_name, "user.email": cfg_email},
            "passed": assert_2,
        })
        assert assert_2, f"Global git config mismatch! Got name={cfg_name}, email={cfg_email}"

        # Initialize temporary repository with standard fixture
        run_git(["init", "-b", "main"], cwd=repo_dir, env=env)

        # Commit A: creates notes.txt with "alpha\n"
        notes_path = os.path.join(repo_dir, "notes.txt")
        with open(notes_path, "w", encoding="utf-8") as f:
            f.write("alpha\n")
        run_git(["add", "notes.txt"], cwd=repo_dir, env=env)
        run_git(["commit", "-m", "Commit A: create notes.txt"], cwd=repo_dir, env=env)
        commit_a = run_git(["rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()

        # Commit B: appends "beta\n"
        with open(notes_path, "a", encoding="utf-8") as f:
            f.write("beta\n")
        run_git(["add", "notes.txt"], cwd=repo_dir, env=env)
        run_git(["commit", "-m", "Commit B: append beta to notes.txt"], cwd=repo_dir, env=env)
        commit_b = run_git(["rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()

        # Create branch topic at B
        run_git(["branch", "topic", commit_b], cwd=repo_dir, env=env)

        # Commit C: adds todo.txt with "one\n" on main
        todo_path = os.path.join(repo_dir, "todo.txt")
        with open(todo_path, "w", encoding="utf-8") as f:
            f.write("one\n")
        run_git(["add", "todo.txt"], cwd=repo_dir, env=env)
        run_git(["commit", "-m", "Commit C: add todo.txt"], cwd=repo_dir, env=env)
        commit_c = run_git(["rev-parse", "HEAD"], cwd=repo_dir, env=env).stdout.strip()

        # Assertion 3: Commits embedded the configured global identity
        commit_author = run_git(["log", "-1", "--format=%an <%ae>"], cwd=repo_dir, env=env).stdout.strip()
        assert_3 = (commit_author == f"{author_name} <{author_email}>")
        report_data["assertions"].append({
            "name": "commit_identity_embedded",
            "description": "Commit objects accurately record configured author name and email",
            "expected_author": f"{author_name} <{author_email}>",
            "actual_author": commit_author,
            "passed": assert_3,
        })
        assert assert_3, f"Unexpected author in commit: {commit_author}"

        # Assertion 4: Negative test — deliberate omission of user identity fails or lacks config
        empty_home = os.path.join(tmpdir, "empty_home")
        os.makedirs(empty_home, exist_ok=True)
        env_omitted = env.copy()
        env_omitted["HOME"] = empty_home
        omitted_cfg = run_git(["config", "--global", "user.name"], cwd=repo_dir, env=env_omitted, check=False)
        assert_4 = (omitted_cfg.returncode != 0)
        report_data["assertions"].append({
            "name": "omission_detection",
            "description": "Deliberately omitting user.name configuration returns non-zero when queried",
            "omitted_returncode": omitted_cfg.returncode,
            "passed": assert_4,
        })
        assert assert_4, "Omission test failed: config unexpectedly present"

        report_data["inputs"] = {
            "commit_a": commit_a,
            "commit_b": commit_b,
            "commit_c": commit_c,
            "configured_author": f"{author_name} <{author_email}>",
        }
        report_data["passed"] = True
        print("[+] All assertions for R03-T038 passed successfully!")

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
