#!/usr/bin/env python3
"""
Automated verification script for Task R03-T044:
Command comparison between persistent git config and git commit --author.

Verifies:
1. Two equivalent fixture repositories with:
   - Branch main
   - Commit A: notes.txt = 'alpha\\n'
   - Commit B: append 'beta\\n' to notes.txt
   - Branch topic created at Commit B
   - Commit C: todo.txt = 'one\\n' on main
   - Default author: Shashi Kant Yadav <shashi.y26329@nst.rishihood.edu.in>
2. Workflow 1 (Guide's operation):
   - Modifies repository configuration via git config user.name and user.email
   - Creates commit
3. Workflow 2 (Second command/flag):
   - Uses git commit --author="Reviewer Person <reviewer@example.invalid>"
4. Comparison assertions:
   - Tree hash equality (identical tree objects created from identical index modifications)
   - Author field equality (%an <%ae> matches in both)
   - Committer field divergence (%cn <%ce> updated in workflow 1, retained default in workflow 2)
   - Configuration persistence divergence (.git/config changed in workflow 1, untouched in workflow 2)
   - Subsequent commit behavior (workflow 1 retains new author, workflow 2 reverts to default author)
"""

import json
import os
import shutil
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


def create_fixture(repo_dir, git_env):
    repo_dir.mkdir(parents=True, exist_ok=True)
    run_cmd(["git", "init", "-b", "main"], cwd=repo_dir, env=git_env)
    run_cmd(["git", "config", "user.name", git_env["GIT_AUTHOR_NAME"]], cwd=repo_dir, env=git_env)
    run_cmd(["git", "config", "user.email", git_env["GIT_AUTHOR_EMAIL"]], cwd=repo_dir, env=git_env)

    # Commit A: creates notes.txt with "alpha\n"
    notes_path = repo_dir / "notes.txt"
    notes_path.write_text("alpha\n", encoding="utf-8")
    run_cmd(["git", "add", "notes.txt"], cwd=repo_dir, env=git_env)
    run_cmd(["git", "commit", "-m", "Commit A: create notes.txt"], cwd=repo_dir, env=git_env)
    commit_a = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=git_env).stdout.strip()

    # Commit B: appends "beta\n"
    with notes_path.open("a", encoding="utf-8") as f:
        f.write("beta\n")
    run_cmd(["git", "add", "notes.txt"], cwd=repo_dir, env=git_env)
    run_cmd(["git", "commit", "-m", "Commit B: append beta"], cwd=repo_dir, env=git_env)
    commit_b = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=git_env).stdout.strip()

    # Branch topic at Commit B
    run_cmd(["git", "branch", "topic", commit_b], cwd=repo_dir, env=git_env)

    # Commit C: adds todo.txt with "one\n" on main
    todo_path = repo_dir / "todo.txt"
    todo_path.write_text("one\n", encoding="utf-8")
    run_cmd(["git", "add", "todo.txt"], cwd=repo_dir, env=git_env)
    run_cmd(["git", "commit", "-m", "Commit C: add todo.txt"], cwd=repo_dir, env=git_env)
    commit_c = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=git_env).stdout.strip()
    tree_c = run_cmd(["git", "rev-parse", "HEAD^{tree}"], cwd=repo_dir, env=git_env).stdout.strip()

    return {
        "commit_a": commit_a,
        "commit_b": commit_b,
        "commit_c": commit_c,
        "tree_c": tree_c,
    }


def main():
    base_dir = Path(__file__).resolve().parent
    evidence_file = base_dir / "evidence.json"
    results_file = base_dir / "results.txt"

    git_ver = run_cmd(["git", "--version"], cwd=base_dir).stdout.strip()
    python_ver = sys.version.replace("\n", " ")

    evidence = {
        "task_id": "R03-T044",
        "student": {
            "name": "Shashi Kant Yadav",
            "roll_no": "2601010329",
            "email": "shashi.y26329@nst.rishihood.edu.in",
        },
        "tool_versions": {
            "git": git_ver,
            "python": python_ver,
        },
        "inputs": {
            "author_name": "Shashi Kant Yadav",
            "author_email": "shashi.y26329@nst.rishihood.edu.in",
            "default_branch": "main",
            "feature_branch": "topic",
            "override_name": "Reviewer Person",
            "override_email": "reviewer@example.invalid",
        },
        "steps": [],
        "assertions": [],
        "status": "IN_PROGRESS",
    }

    with tempfile.TemporaryDirectory(prefix="git_config_cmp_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        repo1_dir = tmp_path / "repo1_config"
        repo2_dir = tmp_path / "repo2_author_flag"

        git_env = os.environ.copy()
        git_env["GIT_AUTHOR_NAME"] = "Shashi Kant Yadav"
        git_env["GIT_AUTHOR_EMAIL"] = "shashi.y26329@nst.rishihood.edu.in"
        git_env["GIT_COMMITTER_NAME"] = "Shashi Kant Yadav"
        git_env["GIT_COMMITTER_EMAIL"] = "shashi.y26329@nst.rishihood.edu.in"
        git_env["LC_ALL"] = "C"

        # Initialize base fixture in repo1 and create an exact clone/copy in repo2
        fixture1 = create_fixture(repo1_dir, git_env)
        shutil.copytree(repo1_dir, repo2_dir)

        evidence["inputs"]["fixture1_commit_c"] = fixture1["commit_c"]
        evidence["inputs"]["fixture2_commit_c"] = fixture1["commit_c"]

        # Switch both to branch topic
        run_cmd(["git", "checkout", "topic"], cwd=repo1_dir, env=git_env)
        run_cmd(["git", "checkout", "topic"], cwd=repo2_dir, env=git_env)

        # Stage identical changes in both repos: patch.txt = "fix\n"
        patch1 = repo1_dir / "patch.txt"
        patch1.write_text("fix\n", encoding="utf-8")
        run_cmd(["git", "add", "patch.txt"], cwd=repo1_dir, env=git_env)

        patch2 = repo2_dir / "patch.txt"
        patch2.write_text("fix\n", encoding="utf-8")
        run_cmd(["git", "add", "patch.txt"], cwd=repo2_dir, env=git_env)

        # ---------------------------------------------------------
        # Workflow 1: Guide's operation (git config + git commit)
        # ---------------------------------------------------------
        run_cmd(["git", "config", "user.name", "Reviewer Person"], cwd=repo1_dir, env=git_env)
        run_cmd(["git", "config", "user.email", "reviewer@example.invalid"], cwd=repo1_dir, env=git_env)
        # Clear GIT_AUTHOR_* from env so git relies strictly on git config
        w1_env = git_env.copy()
        w1_env.pop("GIT_AUTHOR_NAME", None)
        w1_env.pop("GIT_AUTHOR_EMAIL", None)
        w1_env.pop("GIT_COMMITTER_NAME", None)
        w1_env.pop("GIT_COMMITTER_EMAIL", None)

        run_cmd(["git", "commit", "-m", "Commit via git config"], cwd=repo1_dir, env=w1_env)
        w1_commit = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo1_dir, env=w1_env).stdout.strip()
        w1_tree = run_cmd(["git", "rev-parse", "HEAD^{tree}"], cwd=repo1_dir, env=w1_env).stdout.strip()
        w1_author = run_cmd(["git", "log", "-1", "--format=%an <%ae>"], cwd=repo1_dir, env=w1_env).stdout.strip()
        w1_committer = run_cmd(["git", "log", "-1", "--format=%cn <%ce>"], cwd=repo1_dir, env=w1_env).stdout.strip()
        w1_config_user = run_cmd(["git", "config", "--local", "user.name"], cwd=repo1_dir, env=w1_env).stdout.strip()

        evidence["steps"].append({
            "workflow": "workflow_1_git_config",
            "commit": w1_commit,
            "tree": w1_tree,
            "author": w1_author,
            "committer": w1_committer,
            "config_user": w1_config_user,
        })

        # ---------------------------------------------------------
        # Workflow 2: Second command/flag (git commit --author)
        # ---------------------------------------------------------
        w2_env = git_env.copy()
        w2_env.pop("GIT_AUTHOR_NAME", None)
        w2_env.pop("GIT_AUTHOR_EMAIL", None)
        w2_env.pop("GIT_COMMITTER_NAME", None)
        w2_env.pop("GIT_COMMITTER_EMAIL", None)

        run_cmd(
            ["git", "commit", "--author=Reviewer Person <reviewer@example.invalid>", "-m", "Commit via --author flag"],
            cwd=repo2_dir,
            env=w2_env,
        )
        w2_commit = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo2_dir, env=w2_env).stdout.strip()
        w2_tree = run_cmd(["git", "rev-parse", "HEAD^{tree}"], cwd=repo2_dir, env=w2_env).stdout.strip()
        w2_author = run_cmd(["git", "log", "-1", "--format=%an <%ae>"], cwd=repo2_dir, env=w2_env).stdout.strip()
        w2_committer = run_cmd(["git", "log", "-1", "--format=%cn <%ce>"], cwd=repo2_dir, env=w2_env).stdout.strip()
        w2_config_user = run_cmd(["git", "config", "--local", "user.name"], cwd=repo2_dir, env=w2_env).stdout.strip()

        evidence["steps"].append({
            "workflow": "workflow_2_author_flag",
            "commit": w2_commit,
            "tree": w2_tree,
            "author": w2_author,
            "committer": w2_committer,
            "config_user": w2_config_user,
        })

        # ---------------------------------------------------------
        # Subsequent commit test in both workflows
        # ---------------------------------------------------------
        (repo1_dir / "followup.txt").write_text("followup 1\n", encoding="utf-8")
        run_cmd(["git", "add", "followup.txt"], cwd=repo1_dir, env=w1_env)
        run_cmd(["git", "commit", "-m", "Subsequent commit in repo1"], cwd=repo1_dir, env=w1_env)
        w1_subsequent_author = run_cmd(["git", "log", "-1", "--format=%an <%ae>"], cwd=repo1_dir, env=w1_env).stdout.strip()

        (repo2_dir / "followup.txt").write_text("followup 2\n", encoding="utf-8")
        run_cmd(["git", "add", "followup.txt"], cwd=repo2_dir, env=w2_env)
        run_cmd(["git", "commit", "-m", "Subsequent commit in repo2"], cwd=repo2_dir, env=w2_env)
        w2_subsequent_author = run_cmd(["git", "log", "-1", "--format=%an <%ae>"], cwd=repo2_dir, env=w2_env).stdout.strip()

        # ---------------------------------------------------------
        # Meaningful State Assertions
        # ---------------------------------------------------------
        # Fact 1: Tree hashes are identical (equivalent index modifications produce equivalent trees)
        fact_1 = {
            "fact": "Both workflows produce identical root tree objects from identical staged changes",
            "workflow_1_tree": w1_tree,
            "workflow_2_tree": w2_tree,
            "passed": bool(w1_tree == w2_tree),
        }
        assert fact_1["passed"], f"Tree mismatch: {w1_tree} != {w2_tree}"
        evidence["assertions"].append(fact_1)

        # Fact 2: Author identity (%an <%ae>) is identical in both commits
        fact_2 = {
            "fact": "Author identity is identically set to the specified override in both workflows",
            "expected_author": "Reviewer Person <reviewer@example.invalid>",
            "workflow_1_author": w1_author,
            "workflow_2_author": w2_author,
            "passed": bool(
                w1_author == "Reviewer Person <reviewer@example.invalid>"
                and w2_author == "Reviewer Person <reviewer@example.invalid>"
            ),
        }
        assert fact_2["passed"], "Author identity mismatch"
        evidence["assertions"].append(fact_2)

        # Fact 3: Committer field divergence (%cn <%ce>)
        fact_3 = {
            "fact": "Committer field differs: updated to new identity in workflow 1, retained default identity in workflow 2",
            "workflow_1_committer": w1_committer,
            "workflow_2_committer": w2_committer,
            "passed": bool(
                w1_committer == "Reviewer Person <reviewer@example.invalid>"
                and w2_committer == "Shashi Kant Yadav <shashi.y26329@nst.rishihood.edu.in>"
            ),
        }
        assert fact_3["passed"], f"Committer assertion failed: {w1_committer} vs {w2_committer}"
        evidence["assertions"].append(fact_3)

        # Fact 4: Repository configuration persistence divergence
        fact_4 = {
            "fact": "Repository config differs: .git/config updated in workflow 1, untouched in workflow 2",
            "workflow_1_config_user": w1_config_user,
            "workflow_2_config_user": w2_config_user,
            "passed": bool(
                w1_config_user == "Reviewer Person"
                and w2_config_user == "Shashi Kant Yadav"
            ),
        }
        assert fact_4["passed"], f"Config persistence failed: {w1_config_user} vs {w2_config_user}"
        evidence["assertions"].append(fact_4)

        # Fact 5: Subsequent commit author persistence divergence
        fact_5 = {
            "fact": "Subsequent commit without flags: workflow 1 continues new author, workflow 2 reverts to default author",
            "workflow_1_subsequent_author": w1_subsequent_author,
            "workflow_2_subsequent_author": w2_subsequent_author,
            "passed": bool(
                w1_subsequent_author == "Reviewer Person <reviewer@example.invalid>"
                and w2_subsequent_author == "Shashi Kant Yadav <shashi.y26329@nst.rishihood.edu.in>"
            ),
        }
        assert fact_5["passed"], "Subsequent author behavior assertion failed"
        evidence["assertions"].append(fact_5)

        evidence["status"] = "PASSED"

    # Write evidence and human-readable results
    base_dir.mkdir(parents=True, exist_ok=True)
    with evidence_file.open("w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)

    with results_file.open("w", encoding="utf-8") as f:
        f.write("=== Task R03-T044 Verification Results ===\n")
        f.write(f"Status: {evidence['status']}\n")
        f.write(f"Student: {evidence['student']['name']} ({evidence['student']['roll_no']})\n")
        f.write(f"Email: {evidence['student']['email']}\n")
        f.write(f"Git Version: {git_ver}\n")
        f.write(f"Python Version: {python_ver}\n\n")
        f.write("Assertions:\n")
        for i, assertion in enumerate(evidence["assertions"], start=1):
            f.write(f"[{'PASS' if assertion['passed'] else 'FAIL'}] Fact {i}: {assertion['fact']}\n")

    print(f"Task R03-T044 verification PASSED with {len(evidence['assertions'])} assertions.")


if __name__ == "__main__":
    main()
