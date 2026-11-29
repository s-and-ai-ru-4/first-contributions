#!/usr/bin/env python3
"""
Automated verification script for Task R03-T042: Git squashing recovery exercise.

Verifies:
1. Setup of temporary Git repository with author Course Student <student@example.invalid>.
2. Creation of Commit A (notes.txt = 'alpha\\n'), Commit B (append 'beta\\n'),
   branch topic at Commit B, and Commit C (todo.txt = 'one\\n').
3. Demonstration of a reversible mistake (accidental squash via git rebase -i).
4. Recovery to original state using documented mechanism (git reset --hard ORIG_HEAD).
5. Meaningful assertions of Git state:
   - Recovered HEAD commit hash matches original pre-rebase Commit C hash.
   - Recovered tree hash matches original root tree hash.
   - Restored file contents match expected contents (notes.txt, todo.txt).
   - Topic branch reference remains at Commit B.
6. Recording of inputs, expected vs actual results, and tool versions in work/R03-T042/.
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

    # Capture tool versions
    git_ver = run_cmd(["git", "--version"], cwd=base_dir).stdout.strip()
    python_ver = sys.version.replace("\n", " ")

    evidence = {
        "task_id": "R03-T042",
        "student": {
            "name": "Shashi Kant Yadav",
            "email": "shashi.y26329@nst.rishihood.edu.in",
        },
        "tool_versions": {
            "git": git_ver,
            "python": python_ver,
        },
        "inputs": {
            "author_name": "Shashi Kant Yadav",
            "author_email": "shashi.y26329@nst.rishihood.edu.in",
            "initial_branch": "main",
            "commit_a_content": "alpha\n",
            "commit_b_content": "beta\n",
            "commit_c_content": "one\n",
            "topic_branch_point": "Commit B",
        },
        "steps": [],
        "assertions": [],
        "status": "IN_PROGRESS",
    }

    with tempfile.TemporaryDirectory(prefix="git_squash_test_") as tmp_dir:
        repo_dir = Path(tmp_dir) / "repo"
        repo_dir.mkdir()

        # Set up Git author/committer environment
        git_env = os.environ.copy()
        git_env["GIT_AUTHOR_NAME"] = "Shashi Kant Yadav"
        git_env["GIT_AUTHOR_EMAIL"] = "shashi.y26329@nst.rishihood.edu.in"
        git_env["GIT_COMMITTER_NAME"] = "Shashi Kant Yadav"
        git_env["GIT_COMMITTER_EMAIL"] = "shashi.y26329@nst.rishihood.edu.in"
        # Ensure standard locale
        git_env["LC_ALL"] = "C"

        # 1. Initialize repo
        run_cmd(["git", "init", "-b", "main"], cwd=repo_dir, env=git_env)
        # Configure local dummy credentials to prevent warnings
        run_cmd(["git", "config", "user.name", "Shashi Kant Yadav"], cwd=repo_dir, env=git_env)
        run_cmd(["git", "config", "user.email", "shashi.y26329@nst.rishihood.edu.in"], cwd=repo_dir, env=git_env)

        # 2. Commit A: create notes.txt with "alpha\n"
        notes_path = repo_dir / "notes.txt"
        notes_path.write_text("alpha\n", encoding="utf-8")
        run_cmd(["git", "add", "notes.txt"], cwd=repo_dir, env=git_env)
        run_cmd(["git", "commit", "-m", "Commit A: create notes.txt"], cwd=repo_dir, env=git_env)
        commit_a_hash = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=git_env).stdout.strip()

        # 3. Commit B: append "beta\n"
        with notes_path.open("a", encoding="utf-8") as f:
            f.write("beta\n")
        run_cmd(["git", "add", "notes.txt"], cwd=repo_dir, env=git_env)
        run_cmd(["git", "commit", "-m", "Commit B: append beta to notes.txt"], cwd=repo_dir, env=git_env)
        commit_b_hash = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=git_env).stdout.strip()

        # 4. Create branch topic at Commit B
        run_cmd(["git", "branch", "topic", commit_b_hash], cwd=repo_dir, env=git_env)

        # 5. Commit C: add todo.txt with "one\n"
        todo_path = repo_dir / "todo.txt"
        todo_path.write_text("one\n", encoding="utf-8")
        run_cmd(["git", "add", "todo.txt"], cwd=repo_dir, env=git_env)
        run_cmd(["git", "commit", "-m", "Commit C: add todo.txt"], cwd=repo_dir, env=git_env)
        commit_c_hash = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=git_env).stdout.strip()
        tree_c_hash = run_cmd(["git", "rev-parse", "HEAD^{tree}"], cwd=repo_dir, env=git_env).stdout.strip()

        evidence["inputs"]["commit_a_hash"] = commit_a_hash
        evidence["inputs"]["commit_b_hash"] = commit_b_hash
        evidence["inputs"]["commit_c_hash"] = commit_c_hash
        evidence["inputs"]["tree_c_hash"] = tree_c_hash

        # Verify initial branch state
        rev_count_before = run_cmd(["git", "rev-list", "--count", "main"], cwd=repo_dir, env=git_env).stdout.strip()
        topic_hash_before = run_cmd(["git", "rev-parse", "topic"], cwd=repo_dir, env=git_env).stdout.strip()
        assert rev_count_before == "3", f"Expected 3 commits on main, found {rev_count_before}"
        assert topic_hash_before == commit_b_hash, "topic branch should point to commit B"

        # 6. Simulate mistake: squash Commit C into Commit B using interactive rebase
        # Script sequence editor to replace 'pick' on second line with 'squash'
        seq_editor_script = repo_dir / "seq_editor.sh"
        seq_editor_script.write_text(
            '#!/bin/sh\nsed -i.bak "2s/^pick/squash/" "$1"\n',
            encoding="utf-8"
        )
        seq_editor_script.chmod(0o755)

        rebase_env = git_env.copy()
        rebase_env["GIT_SEQUENCE_EDITOR"] = str(seq_editor_script)
        rebase_env["GIT_EDITOR"] = "true"  # Accept squashed commit message automatically

        rebase_res = run_cmd(["git", "rebase", "-i", "HEAD~2"], cwd=repo_dir, env=rebase_env)
        squashed_commit_hash = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=git_env).stdout.strip()
        rev_count_after_squash = run_cmd(["git", "rev-list", "--count", "main"], cwd=repo_dir, env=git_env).stdout.strip()

        evidence["steps"].append({
            "step": "squash_mistake",
            "squashed_commit_hash": squashed_commit_hash,
            "rev_count_after_squash": rev_count_after_squash,
        })

        assert rev_count_after_squash == "2", f"Expected 2 commits after squash, got {rev_count_after_squash}"
        assert squashed_commit_hash != commit_c_hash, "Squashed commit hash should differ from commit C"

        # 7. Documented recovery mechanism: git reset --hard ORIG_HEAD
        orig_head_hash = run_cmd(["git", "rev-parse", "ORIG_HEAD"], cwd=repo_dir, env=git_env).stdout.strip()
        evidence["inputs"]["orig_head_hash"] = orig_head_hash
        assert orig_head_hash == commit_c_hash, f"ORIG_HEAD ({orig_head_hash}) must match Commit C ({commit_c_hash})"

        reset_res = run_cmd(["git", "reset", "--hard", "ORIG_HEAD"], cwd=repo_dir, env=git_env)
        evidence["steps"].append({
            "step": "recovery",
            "command": "git reset --hard ORIG_HEAD",
            "output": reset_res.stdout.strip(),
        })

        # 8. Assertions: Verify the expected Git state
        recovered_commit_hash = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir, env=git_env).stdout.strip()
        recovered_tree_hash = run_cmd(["git", "rev-parse", "HEAD^{tree}"], cwd=repo_dir, env=git_env).stdout.strip()
        recovered_rev_count = run_cmd(["git", "rev-list", "--count", "main"], cwd=repo_dir, env=git_env).stdout.strip()
        recovered_notes_content = notes_path.read_text(encoding="utf-8")
        recovered_todo_content = todo_path.read_text(encoding="utf-8")
        recovered_topic_hash = run_cmd(["git", "rev-parse", "topic"], cwd=repo_dir, env=git_env).stdout.strip()

        # Assertion 1: Recovered commit hash matches original Commit C
        fact_1 = {
            "fact": "Recovered HEAD commit hash matches original Commit C",
            "expected": commit_c_hash,
            "actual": recovered_commit_hash,
            "passed": bool(recovered_commit_hash == commit_c_hash),
        }
        assert fact_1["passed"], f"Commit hash mismatch: expected {commit_c_hash}, got {recovered_commit_hash}"
        evidence["assertions"].append(fact_1)

        # Assertion 2: Recovered root tree hash matches original root tree hash
        fact_2 = {
            "fact": "Recovered root tree hash matches original Commit C tree hash",
            "expected": tree_c_hash,
            "actual": recovered_tree_hash,
            "passed": bool(recovered_tree_hash == tree_c_hash),
        }
        assert fact_2["passed"], f"Tree hash mismatch: expected {tree_c_hash}, got {recovered_tree_hash}"
        evidence["assertions"].append(fact_2)

        # Assertion 3: Restored file contents match exact expected file contents
        fact_3 = {
            "fact": "Restored file contents match expected strings exactly",
            "expected": {
                "notes.txt": "alpha\nbeta\n",
                "todo.txt": "one\n",
            },
            "actual": {
                "notes.txt": recovered_notes_content,
                "todo.txt": recovered_todo_content,
            },
            "passed": bool(
                recovered_notes_content == "alpha\nbeta\n"
                and recovered_todo_content == "one\n"
            ),
        }
        assert fact_3["passed"], "Restored file content mismatch"
        evidence["assertions"].append(fact_3)

        # Assertion 4: Commit count on main is restored to 3
        fact_4 = {
            "fact": "Commit count on main branch restored to 3 commits",
            "expected": "3",
            "actual": recovered_rev_count,
            "passed": bool(recovered_rev_count == "3"),
        }
        assert fact_4["passed"], f"Revision count mismatch: expected 3, got {recovered_rev_count}"
        evidence["assertions"].append(fact_4)

        # Assertion 5: Topic branch still points to Commit B
        fact_5 = {
            "fact": "Topic branch remained untouched pointing at Commit B",
            "expected": commit_b_hash,
            "actual": recovered_topic_hash,
            "passed": bool(recovered_topic_hash == commit_b_hash),
        }
        assert fact_5["passed"], f"Topic branch pointer mismatch: expected {commit_b_hash}, got {recovered_topic_hash}"
        evidence["assertions"].append(fact_5)

        evidence["status"] = "PASSED"

    # Save evidence and human-readable summary
    base_dir.mkdir(parents=True, exist_ok=True)
    with evidence_file.open("w", encoding="utf-8") as f:
        json.dump(evidence, f, indent=2)

    with results_file.open("w", encoding="utf-8") as f:
        f.write("=== Task R03-T042 Verification Results ===\n")
        f.write(f"Status: {evidence['status']}\n")
        f.write(f"Git Version: {git_ver}\n")
        f.write(f"Python Version: {python_ver}\n\n")
        f.write("Assertions:\n")
        for i, assertion in enumerate(evidence["assertions"], start=1):
            f.write(f"[{'PASS' if assertion['passed'] else 'FAIL'}] Fact {i}: {assertion['fact']}\n")
            f.write(f"  Expected: {assertion['expected']}\n")
            f.write(f"  Actual:   {assertion['actual']}\n")

    print(f"Task R03-T042 verification PASSED with {len(evidence['assertions'])} assertions.")


if __name__ == "__main__":
    main()
