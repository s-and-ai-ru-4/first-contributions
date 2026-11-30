#!/usr/bin/env python3
"""R03-T045 check: Exercise rebase-vs-merge workflow with spaced paths and `--` disambiguation."""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import tempfile


TASK_ID = "R03-T045"
REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
GUIDE_PATH = REPO_ROOT / "docs/additional-material/git_workflow_scenarios/rebase-vs-merge.md"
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
    assert '"release notes.txt"' in guide_text, "Guide must include quoted 'release notes.txt' example"
    assert '"sample data' in guide_text, "Guide must include quoted 'sample data' example"
    assert "--" in guide_text, "Guide must explain `--` disambiguation"

    checks: list[dict[str, object]] = []

    with tempfile.TemporaryDirectory(prefix="r03-t045-") as tmp:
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

        # Switch to topic
        run(["git", "switch", "topic"], repo, env)
        head_branch = run(["git", "branch", "--show-current"], repo, env).stdout.strip()
        assert head_branch == "topic", f"Expected branch topic, got {head_branch}"

        # Create spaced file and directory
        (repo / "release notes.txt").write_text("v1.0 initial notes\n", encoding="utf-8")
        (repo / "sample data").mkdir()
        (repo / "sample data" / "summary.txt").write_text("sample row\n", encoding="utf-8")

        # 1. Unquoted path fails (simulated shell word-splitting on spaces)
        unquoted_add = run(["git", "add", "release", "notes.txt"], repo, env, check=False)
        assert unquoted_add.returncode != 0, "Expected unquoted `git add release notes.txt` to fail"
        assert "pathspec 'release'" in unquoted_add.stderr, f"Unexpected stderr: {unquoted_add.stderr}"
        checks.append({
            "name": "unquoted_git_add_fails",
            "input": 'git add release notes.txt',
            "expected": "non-zero exit with pathspec error for 'release'",
            "actual_returncode": unquoted_add.returncode,
            "actual_stderr": unquoted_add.stderr.strip(),
            "passed": True,
        })

        # 2. Quoted paths stage and commit cleanly, then rebase onto main
        run(["git", "add", "release notes.txt", "sample data/summary.txt"], repo, env)
        run(["git", "commit", "-m", "D: add release notes and sample data"], repo, env)
        oid_d_before = run(["git", "rev-parse", "HEAD"], repo, env).stdout.strip()

        rebase_res = run(["git", "rebase", "main"], repo, env)
        oid_d_after = run(["git", "rev-parse", "HEAD"], repo, env).stdout.strip()

        # State assertions after rebase
        run(["git", "merge-base", "--is-ancestor", oid_c, "topic"], repo, env)
        ahead_count = int(run(["git", "rev-list", "--count", "main..topic"], repo, env).stdout.strip())
        assert ahead_count == 1, f"Expected 1 commit on topic ahead of main, got {ahead_count}"
        assert oid_d_after != oid_d_before, "Rebase must produce a new commit OID on topic"

        tree_files = set(
            run(["git", "ls-tree", "-r", "--name-only", "topic"], repo, env).stdout.splitlines()
        )
        expected_files = {"notes.txt", "todo.txt", "release notes.txt", "sample data/summary.txt"}
        assert tree_files == expected_files, f"Expected {expected_files}, got {tree_files}"
        checks.append({
            "name": "rebase_preserves_spaced_paths",
            "input": 'git add "release notes.txt" "sample data/summary.txt" && git commit && git rebase main',
            "expected": "topic rebased onto C with spaced paths intact in tree",
            "actual_oid_before": oid_d_before,
            "actual_oid_after": oid_d_after,
            "actual_main_c_oid": oid_c,
            "actual_tree_files": sorted(tree_files),
            "actual_stdout": rebase_res.stdout.strip(),
            "passed": True,
        })

        # 3. git checkout with spaced path: unquoted fails, quoted with -- restores file
        (repo / "release notes.txt").write_text("accidental edit\n", encoding="utf-8")
        unquoted_co = run(["git", "checkout", "--", "release", "notes.txt"], repo, env, check=False)
        assert unquoted_co.returncode != 0, "Expected unquoted `git checkout -- release notes.txt` to fail"

        run(["git", "checkout", "--", "release notes.txt"], repo, env)
        restored_text = (repo / "release notes.txt").read_text(encoding="utf-8")
        assert restored_text == "v1.0 initial notes\n", f"Unexpected content: {restored_text!r}"
        checks.append({
            "name": "checkout_spaced_path_quoting",
            "input": 'git checkout -- "release notes.txt"',
            "expected": "unquoted fails; quoted restores 'v1.0 initial notes\\n'",
            "actual_unquoted_rc": unquoted_co.returncode,
            "actual_unquoted_stderr": unquoted_co.stderr.strip(),
            "actual_restored_content": restored_text,
            "passed": True,
        })

        # 4. Filename vs revision ambiguity: branch 'topic' vs tracked file 'topic'
        (repo / "topic").write_text("committed topic file\n", encoding="utf-8")
        run(["git", "add", "topic"], repo, env)
        run(["git", "commit", "-m", "E: add file named topic"], repo, env)
        (repo / "topic").write_text("dirty topic file\n", encoding="utf-8")

        ambig_co = run(["git", "checkout", "topic"], repo, env)
        assert (repo / "topic").read_text(encoding="utf-8") == "dirty topic file\n", (
            "Without --, `git checkout topic` should resolve as branch and leave file modified"
        )

        run(["git", "checkout", "--", "topic"], repo, env)
        assert (repo / "topic").read_text(encoding="utf-8") == "committed topic file\n", (
            "With --, `git checkout -- topic` must restore the file"
        )
        checks.append({
            "name": "checkout_filename_vs_revision_ambiguity",
            "input": "git checkout topic vs git checkout -- topic",
            "expected": "without -- keeps dirty file (resolves branch); with -- restores file",
            "actual_without_dashdash_stdout": ambig_co.stdout.strip(),
            "actual_without_dashdash_stderr": ambig_co.stderr.strip(),
            "actual_with_dashdash_content": (repo / "topic").read_text(encoding="utf-8"),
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
