#!/usr/bin/env python3
"""R03-T046 check: Demonstrate a violated precondition for resetting/reverting a commit and its minimal fix."""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import tempfile


TASK_ID = "R03-T046"
REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
GUIDE_PATH = REPO_ROOT / "docs/additional-material/git_workflow_scenarios/resetting-a-commit.md"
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
    assert "Triggering state" in guide_text, "Guide must document the triggering state"
    assert "Error category" in guide_text, "Guide must document the error category"
    assert "git stash" in guide_text, "Guide must document the corrected command"

    checks: list[dict[str, object]] = []

    with tempfile.TemporaryDirectory(prefix="r03-t046-") as tmp:
        repo = pathlib.Path(tmp) / "repo"
        repo.mkdir()

        run(["git", "init", "-b", "main"], repo, env)
        run(["git", "config", "user.name", "Course Student"], repo, env)
        run(["git", "config", "user.email", "student@example.invalid"], repo, env)

        # Commit A: create notes.txt with "alpha\n"
        (repo / "notes.txt").write_text("alpha\n", encoding="utf-8")
        run(["git", "add", "notes.txt"], repo, env)
        run(["git", "commit", "-m", "A: create notes.txt"], repo, env)
        oid_a = run(["git", "rev-parse", "HEAD"], repo, env).stdout.strip()

        # Commit B: append "beta\n"
        (repo / "notes.txt").write_text("alpha\nbeta\n", encoding="utf-8")
        run(["git", "add", "notes.txt"], repo, env)
        run(["git", "commit", "-m", "B: append beta"], repo, env)
        oid_b = run(["git", "rev-parse", "HEAD"], repo, env).stdout.strip()

        # Create branch topic at B
        run(["git", "branch", "topic", oid_b], repo, env)

        # Commit C on main: add todo.txt with "one\n"
        (repo / "todo.txt").write_text("one\n", encoding="utf-8")
        run(["git", "add", "todo.txt"], repo, env)
        run(["git", "commit", "-m", "C: add todo.txt"], repo, env)
        oid_c = run(["git", "rev-parse", "HEAD"], repo, env).stdout.strip()

        # Violated precondition: uncommitted local changes in notes.txt before reverting B
        dirty_content = "alpha\nbeta\nuncommitted local edit\n"
        (repo / "notes.txt").write_text(dirty_content, encoding="utf-8")

        bad_revert = run(["git", "revert", "--no-edit", oid_b], repo, env, check=False)
        assert bad_revert.returncode != 0, "Expected `git revert` with dirty notes.txt to fail"
        combined_err = (bad_revert.stdout + "\n" + bad_revert.stderr).lower()
        assert "local changes" in combined_err or "overwritten" in combined_err, (
            f"Expected dirty-worktree category diagnostic, got: {bad_revert.stderr}"
        )
        assert run(["git", "rev-parse", "HEAD"], repo, env).stdout.strip() == oid_c, (
            "Failed revert must leave HEAD unchanged at C"
        )
        assert (repo / "notes.txt").read_text(encoding="utf-8") == dirty_content, (
            "Failed revert must preserve local edits in notes.txt"
        )
        checks.append({
            "name": "violated_precondition_dirty_worktree_fails",
            "input": f"dirty notes.txt + git revert --no-edit {oid_b[:7]}",
            "expected": "non-zero exit (dirty working tree / local changes conflict); HEAD stays at C",
            "actual_returncode": bad_revert.returncode,
            "actual_stderr": bad_revert.stderr.strip(),
            "actual_head_oid": oid_c,
            "passed": True,
        })

        # Smallest correction: stash uncommitted changes, then revert B
        run(["git", "stash", "push", "-m", "wip"], repo, env)
        good_revert = run(["git", "revert", "--no-edit", oid_b], repo, env)
        oid_revert = run(["git", "rev-parse", "HEAD"], repo, env).stdout.strip()
        assert oid_revert != oid_c, "Successful revert must advance HEAD with a new commit"

        parent_oid = run(["git", "rev-parse", "HEAD^"], repo, env).stdout.strip()
        assert parent_oid == oid_c, f"Revert commit parent must be C ({oid_c}), got {parent_oid}"

        notes_after = (repo / "notes.txt").read_text(encoding="utf-8")
        todo_after = (repo / "todo.txt").read_text(encoding="utf-8")
        assert notes_after == "alpha\n", f"Expected notes.txt reverted to 'alpha\\n', got {notes_after!r}"
        assert todo_after == "one\n", f"Expected todo.txt from C to remain 'one\\n', got {todo_after!r}"

        subject = run(["git", "log", "-1", "--format=%s", "HEAD"], repo, env).stdout.strip()
        assert subject.startswith("Revert "), f"Expected default Revert commit message, got {subject!r}"

        # Branch topic must remain untouched at B
        topic_oid = run(["git", "rev-parse", "topic"], repo, env).stdout.strip()
        assert topic_oid == oid_b, f"Branch topic should remain at B ({oid_b}), got {topic_oid}"

        checks.append({
            "name": "repaired_after_stash_succeeds",
            "input": f"git stash push -m wip && git revert --no-edit {oid_b[:7]}",
            "expected": "exit 0; HEAD advances past C; notes.txt=='alpha\\n'; todo.txt=='one\\n'",
            "actual_returncode": good_revert.returncode,
            "actual_revert_oid": oid_revert,
            "actual_subject": subject,
            "actual_notes": notes_after,
            "actual_todo": todo_after,
            "actual_topic_oid": topic_oid,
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
