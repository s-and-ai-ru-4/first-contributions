#!/usr/bin/env python3
"""R03-T049 check: Verify prediction, execution, and object-level explanation for reverting a commit."""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import tempfile


TASK_ID = "R03-T049"
REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
GUIDE_PATH = REPO_ROOT / "docs/additional-material/git_workflow_scenarios/reverting-a-commit.md"
WORK_DIR = pathlib.Path(__file__).resolve().parent


def make_env() -> dict[str, str]:
    return {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"),
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_SYSTEM": "/dev/null",
        "LC_ALL": "C",
    }


def run(
    cmd: list[str],
    cwd: pathlib.Path,
    env: dict[str, str],
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=cwd,
        env=env,
        text=True,
        capture_output=True,
        check=check,
    )


def main() -> int:
    env = make_env()
    git_ver = run(["git", "--version"], REPO_ROOT, env).stdout.strip()
    py_ver = sys.version.split()[0]

    guide_text = GUIDE_PATH.read_text(encoding="utf-8")
    for marker in ("Worked Exercise", "Predict", "Index", "Working tree", "notes.txt", "todo.txt"):
        assert marker in guide_text, f"Guide must include worked exercise section/detail: {marker}"

    checks: list[dict[str, object]] = []

    with tempfile.TemporaryDirectory(prefix="r03-t049-") as tmp:
        tmp_path = pathlib.Path(tmp)
        bare = tmp_path / "origin.git"
        repo = tmp_path / "repo"

        # Local bare remote via file:// URL
        run(["git", "init", "--bare", "-b", "main", str(bare)], tmp_path, env)
        bare_url = bare.resolve().as_uri()

        repo.mkdir()
        run(["git", "init", "-b", "main"], repo, env)
        run(["git", "config", "--local", "user.name", "Course Student"], repo, env)
        run(["git", "config", "--local", "user.email", "student@example.invalid"], repo, env)
        run(["git", "remote", "add", "origin", bare_url], repo, env)

        # Commit A: create notes.txt with "alpha\n"
        (repo / "notes.txt").write_text("alpha\n", encoding="utf-8")
        run(["git", "add", "notes.txt"], repo, env)
        run(["git", "commit", "-m", "A: create notes.txt"], repo, env)
        oid_a = run(["git", "rev-parse", "HEAD"], repo, env).stdout.strip()
        blob_notes_a = run(["git", "rev-parse", f"{oid_a}:notes.txt"], repo, env).stdout.strip()

        # Commit B: append "beta\n"
        (repo / "notes.txt").write_text("alpha\nbeta\n", encoding="utf-8")
        run(["git", "add", "notes.txt"], repo, env)
        run(["git", "commit", "-m", "B: append beta"], repo, env)
        oid_b = run(["git", "rev-parse", "HEAD"], repo, env).stdout.strip()

        # Branch topic at B
        run(["git", "branch", "topic", oid_b], repo, env)

        # Commit C: add todo.txt with "one\n"
        (repo / "todo.txt").write_text("one\n", encoding="utf-8")
        run(["git", "add", "todo.txt"], repo, env)
        run(["git", "commit", "-m", "C: add todo.txt"], repo, env)
        oid_c = run(["git", "rev-parse", "HEAD"], repo, env).stdout.strip()
        tree_c = run(["git", "rev-parse", f"{oid_c}^{{tree}}"], repo, env).stdout.strip()
        blob_notes_c = run(["git", "rev-parse", f"{oid_c}:notes.txt"], repo, env).stdout.strip()
        blob_todo_c = run(["git", "rev-parse", f"{oid_c}:todo.txt"], repo, env).stdout.strip()

        # Push initial main (A, B, C) to bare remote
        run(["git", "push", "-u", "origin", "main"], repo, env)

        # Execute git revert on B using abbreviated 7-char SHA
        run(["git", "revert", "--no-edit", oid_b[:7]], repo, env)
        oid_r = run(["git", "rev-parse", "HEAD"], repo, env).stdout.strip()
        tree_r = run(["git", "rev-parse", f"{oid_r}^{{tree}}"], repo, env).stdout.strip()
        blob_notes_r = run(["git", "rev-parse", f"{oid_r}:notes.txt"], repo, env).stdout.strip()
        blob_todo_r = run(["git", "rev-parse", f"{oid_r}:todo.txt"], repo, env).stdout.strip()

        # Assertion 1: Ref predictions (HEAD/main advanced to new commit R on top of C; topic untouched at B; origin/main still at C before push)
        assert oid_r != oid_c, "Revert must create a new commit R"
        assert run(["git", "rev-parse", "HEAD^"], repo, env).stdout.strip() == oid_c
        assert int(run(["git", "rev-list", "--count", "main"], repo, env).stdout.strip()) == 4
        assert run(["git", "rev-parse", "topic"], repo, env).stdout.strip() == oid_b
        assert run(["git", "rev-parse", "origin/main"], repo, env).stdout.strip() == oid_c
        subject_r = run(["git", "log", "-1", "--format=%s", oid_r], repo, env).stdout.strip()
        assert subject_r.startswith("Revert "), f"Expected default Revert subject, got {subject_r!r}"
        checks.append({
            "name": "ref_state_after_revert",
            "input": f"git revert --no-edit {oid_b[:7]}",
            "expected": "new commit R (parent C, subject starts with 'Revert '), count==4, topic==B, origin/main==C",
            "actual_revert_oid": oid_r,
            "actual_subject": subject_r,
            "actual_topic_oid": oid_b,
            "actual_origin_main_before_push": oid_c,
            "passed": True,
        })

        # Assertion 2: Object-level changes (tree_r != tree_c; notes.txt blob reverted to A's blob; todo.txt blob unchanged from C)
        assert tree_r != tree_c, "Revert must produce a new tree object"
        assert blob_notes_r == blob_notes_a and blob_notes_r != blob_notes_c, (
            f"Expected notes.txt blob {blob_notes_a}, got {blob_notes_r}"
        )
        assert blob_todo_r == blob_todo_c, (
            f"Expected todo.txt blob {blob_todo_c} preserved, got {blob_todo_r}"
        )
        checks.append({
            "name": "object_level_changes_verified",
            "input": "git rev-parse HEAD^{tree} HEAD:notes.txt HEAD:todo.txt",
            "expected": "tree_r != tree_c; notes.txt blob == A's blob; todo.txt blob == C's blob",
            "actual_tree_c": tree_c,
            "actual_tree_r": tree_r,
            "actual_notes_blob_a": blob_notes_a,
            "actual_notes_blob_r": blob_notes_r,
            "actual_todo_blob_c": blob_todo_c,
            "actual_todo_blob_r": blob_todo_r,
            "passed": True,
        })

        # Assertion 3: Index and working tree clean with exact file contents
        staged = run(["git", "diff", "--cached", "--name-only"], repo, env).stdout.splitlines()
        status = run(["git", "status", "--short"], repo, env).stdout.splitlines()
        notes_text = (repo / "notes.txt").read_text(encoding="utf-8")
        todo_text = (repo / "todo.txt").read_text(encoding="utf-8")
        assert staged == [], f"Expected empty index, got {staged}"
        assert status == [], f"Expected clean working tree, got {status}"
        assert notes_text == "alpha\n", f"Expected notes.txt == 'alpha\\n', got {notes_text!r}"
        assert todo_text == "one\n", f"Expected todo.txt == 'one\\n', got {todo_text!r}"
        checks.append({
            "name": "index_and_worktree_state_verified",
            "input": "git diff --cached --name-only && git status --short",
            "expected": "clean index & worktree; notes.txt=='alpha\\n'; todo.txt=='one\\n'",
            "actual_staged": staged,
            "actual_status": status,
            "actual_notes": notes_text,
            "actual_todo": todo_text,
            "passed": True,
        })

        # Assertion 4: Fast-forward push to local bare remote succeeds cleanly
        run(["git", "push", "origin", "main"], repo, env)
        remote_main_oid = run(["git", "rev-parse", "refs/heads/main"], bare, env).stdout.strip()
        assert remote_main_oid == oid_r, f"Expected remote main at {oid_r}, got {remote_main_oid}"
        checks.append({
            "name": "push_to_file_remote_succeeds",
            "input": f"git push origin main ({bare_url})",
            "expected": "fast-forward push exits 0; bare origin refs/heads/main == R",
            "actual_remote_main_oid": remote_main_oid,
            "passed": True,
        })

        results = {
            "task_id": TASK_ID,
            "tool_versions": {"git": git_ver, "python": py_ver},
            "setup": {
                "branch_main": "main",
                "branch_topic_base": oid_b,
                "commit_a_oid": oid_a,
                "commit_b_oid": oid_b,
                "commit_c_oid": oid_c,
                "author": "Course Student <student@example.invalid>",
            },
            "checks": checks,
            "all_passed": True,
        }

    (WORK_DIR / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    md_lines = [
        f"# {TASK_ID} Verification Evidence",
        "",
        f"- **Git version**: `{git_ver}`",
        f"- **Python version**: `{py_ver}`",
        "- **Author**: `Course Student <student@example.invalid>`",
        "",
        "## Checks",
        "",
    ]
    for c in checks:
        md_lines.append(f"- `{c['name']}`: PASS (input: `{c['input']}`; expected: {c['expected']})")
    md_lines.append("")
    (WORK_DIR / "evidence.md").write_text("\n".join(md_lines), encoding="utf-8")

    print(f"{TASK_ID}: all {len(checks)} checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
