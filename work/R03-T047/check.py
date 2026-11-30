#!/usr/bin/env python3
"""R03-T047 check: Verify all prerequisites (repo state, branch, staged changes, local config) for resetting-a-commit."""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import tempfile


TASK_ID = "R03-T047"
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
    for heading in ("Repository state", "Current branch", "Staged changes", "Required config"):
        assert heading in guide_text, f"Guide must explicitly document prerequisite: {heading}"

    checks: list[dict[str, object]] = []

    with tempfile.TemporaryDirectory(prefix="r03-t047-") as tmp:
        repo = pathlib.Path(tmp) / "repo"
        repo.mkdir()

        run(["git", "init", "-b", "main"], repo, env)

        # Prerequisite 4: local config only; global config remains untouched/empty
        global_list = run(["git", "config", "--global", "--list"], repo, env, check=False)
        assert global_list.stdout.strip() == "", "Global git config should not be read or modified"

        run(["git", "config", "--local", "user.name", "Course Student"], repo, env)
        run(["git", "config", "--local", "user.email", "student@example.invalid"], repo, env)
        local_name = run(["git", "config", "--local", "user.name"], repo, env).stdout.strip()
        local_email = run(["git", "config", "--local", "user.email"], repo, env).stdout.strip()
        assert local_name == "Course Student"
        assert local_email == "student@example.invalid"
        checks.append({
            "name": "prereq_local_config_only",
            "input": "git config --local user.name/email with GIT_CONFIG_GLOBAL=/dev/null",
            "expected": "local author set to Course Student <student@example.invalid>; global untouched",
            "actual_local_name": local_name,
            "actual_local_email": local_email,
            "actual_global_list": global_list.stdout.strip(),
            "passed": True,
        })

        # Create commits A, B, topic at B, and C
        (repo / "notes.txt").write_text("alpha\n", encoding="utf-8")
        run(["git", "add", "notes.txt"], repo, env)
        run(["git", "commit", "-m", "A: create notes.txt"], repo, env)
        oid_a = run(["git", "rev-parse", "HEAD"], repo, env).stdout.strip()

        (repo / "notes.txt").write_text("alpha\nbeta\n", encoding="utf-8")
        run(["git", "add", "notes.txt"], repo, env)
        run(["git", "commit", "-m", "B: append beta"], repo, env)
        oid_b = run(["git", "rev-parse", "HEAD"], repo, env).stdout.strip()

        run(["git", "branch", "topic", oid_b], repo, env)

        (repo / "todo.txt").write_text("one\n", encoding="utf-8")
        run(["git", "add", "todo.txt"], repo, env)
        run(["git", "commit", "-m", "C: add todo.txt"], repo, env)
        oid_c = run(["git", "rev-parse", "HEAD"], repo, env).stdout.strip()

        # Prerequisite 1 & 2: repository state and current branch
        inside_wt = run(["git", "rev-parse", "--is-inside-work-tree"], repo, env).stdout.strip()
        current_branch = run(["git", "branch", "--show-current"], repo, env).stdout.strip()
        commit_count = int(run(["git", "rev-list", "--count", "main"], repo, env).stdout.strip())
        assert inside_wt == "true", f"Expected inside work tree, got {inside_wt}"
        assert current_branch == "main", f"Expected current branch main, got {current_branch}"
        assert commit_count == 3, f"Expected 3 commits on main, got {commit_count}"
        checks.append({
            "name": "prereq_repo_state_and_branch",
            "input": "git rev-parse --is-inside-work-tree && git branch --show-current && git rev-list --count main",
            "expected": "inside work tree == true, branch == main, commit count == 3",
            "actual_inside_work_tree": inside_wt,
            "actual_branch": current_branch,
            "actual_commit_count": commit_count,
            "passed": True,
        })

        # Prerequisite 3: staged changes check + git reset behavior
        (repo / "notes.txt").write_text("alpha\nbeta\ngamma\n", encoding="utf-8")
        run(["git", "add", "notes.txt"], repo, env)
        staged_before = run(["git", "diff", "--cached", "--name-only"], repo, env).stdout.splitlines()
        assert staged_before == ["notes.txt"], f"Expected notes.txt staged, got {staged_before}"

        # Reset main back to B (short 7-char hash as described in the guide)
        run(["git", "reset", oid_b[:7]], repo, env)
        head_after_reset = run(["git", "rev-parse", "HEAD"], repo, env).stdout.strip()
        staged_after = run(["git", "diff", "--cached", "--name-only"], repo, env).stdout.splitlines()
        status_lines = run(["git", "status", "--short"], repo, env).stdout.splitlines()

        assert head_after_reset == oid_b, f"Expected HEAD at B ({oid_b}), got {head_after_reset}"
        assert staged_after == [], f"Expected empty staging area after mixed reset, got {staged_after}"
        assert (repo / "notes.txt").read_text(encoding="utf-8") == "alpha\nbeta\ngamma\n"
        assert (repo / "todo.txt").read_text(encoding="utf-8") == "one\n"
        checks.append({
            "name": "prereq_staged_changes_and_git_reset",
            "input": f"stage notes.txt edit then git reset {oid_b[:7]}",
            "expected": "HEAD moves to B; staging area cleared; working-tree edits preserved",
            "actual_staged_before": staged_before,
            "actual_staged_after": staged_after,
            "actual_head_after_reset": head_after_reset,
            "actual_status_short": status_lines,
            "passed": True,
        })

        # Also verify clean state prerequisite enables git revert using local config
        run(["git", "restore", "notes.txt"], repo, env)
        (repo / "todo.txt").unlink()
        assert run(["git", "status", "--porcelain"], repo, env).stdout.strip() == ""

        run(["git", "revert", "--no-edit", oid_b[:7]], repo, env)
        revert_author = run(["git", "log", "-1", "--format=%an <%ae>", "HEAD"], repo, env).stdout.strip()
        assert revert_author == "Course Student <student@example.invalid>", (
            f"Expected local author on revert commit, got {revert_author}"
        )
        assert (repo / "notes.txt").read_text(encoding="utf-8") == "alpha\n"
        checks.append({
            "name": "clean_state_plus_local_config_enables_revert",
            "input": f"clean worktree + git revert --no-edit {oid_b[:7]}",
            "expected": "revert commit authored by Course Student <student@example.invalid>; notes.txt=='alpha\\n'",
            "actual_revert_author": revert_author,
            "actual_notes_after_revert": (repo / "notes.txt").read_text(encoding="utf-8"),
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
