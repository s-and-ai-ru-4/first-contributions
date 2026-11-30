#!/usr/bin/env python3
"""R03-T048 check: Run the executable guide test, verify omission failure, child failure propagation, and temp cleanup."""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import tempfile


TASK_ID = "R03-T048"
REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
GUIDE_PATH = REPO_ROOT / "docs/additional-material/git_workflow_scenarios/undoing-a-commit.md"
GUIDE_TEST_PATH = REPO_ROOT / "tests/guides/test_undoing_a_commit.py"
WORK_DIR = pathlib.Path(__file__).resolve().parent


def run_cmd(cmd: list[str], cwd: pathlib.Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, env=env, text=True, capture_output=True)


def main() -> int:
    git_ver = run_cmd(["git", "--version"], REPO_ROOT).stdout.strip()
    py_ver = sys.version.split()[0]

    guide_text = GUIDE_PATH.read_text(encoding="utf-8")
    assert "tests/guides/test_undoing_a_commit.py" in guide_text, (
        "Guide must document how to run tests/guides/test_undoing_a_commit.py"
    )
    resolved_link = (GUIDE_PATH.parent / "../../../tests/guides/test_undoing_a_commit.py").resolve()
    assert resolved_link == GUIDE_TEST_PATH.resolve() and GUIDE_TEST_PATH.exists(), (
        "Relative link from guide to test_undoing_a_commit.py must resolve"
    )

    checks: list[dict[str, object]] = []

    # 1. Isolated temp root to verify temp directory cleanup
    with tempfile.TemporaryDirectory(prefix="r03-t048-monitor-") as monitor_tmp:
        child_env = dict(os.environ)
        child_env["TMPDIR"] = monitor_tmp

        pass_proc = run_cmd([sys.executable, str(GUIDE_TEST_PATH)], REPO_ROOT, env=child_env)
        assert pass_proc.returncode == 0, (
            f"Guide test failed unexpectedly: rc={pass_proc.returncode}\n{pass_proc.stderr}"
        )
        leftover_after_pass = list(pathlib.Path(monitor_tmp).iterdir())
        assert leftover_after_pass == [], f"Temp dirs were not cleaned up: {leftover_after_pass}"
        checks.append({
            "name": "guide_test_passes_and_cleans_tempdir",
            "input": "python3 tests/guides/test_undoing_a_commit.py",
            "expected": "exit 0 and 0 leftover temp directories",
            "actual_returncode": pass_proc.returncode,
            "actual_stdout": pass_proc.stdout.strip(),
            "actual_leftover_temp_entries": len(leftover_after_pass),
            "passed": True,
        })

        # 2. Deliberately omit decisive `git reset` command -> must fail non-zero and still clean temp dirs
        omit_proc = run_cmd([sys.executable, str(GUIDE_TEST_PATH), "--omit-reset"], REPO_ROOT, env=child_env)
        assert omit_proc.returncode != 0, "Test MUST fail when decisive `git reset` command is omitted"
        leftover_after_fail = list(pathlib.Path(monitor_tmp).iterdir())
        assert leftover_after_fail == [], f"Temp dirs were not cleaned up on failure: {leftover_after_fail}"
        checks.append({
            "name": "omitting_decisive_reset_fails_and_cleans_tempdir",
            "input": "python3 tests/guides/test_undoing_a_commit.py --omit-reset",
            "expected": "non-zero exit and 0 leftover temp directories",
            "actual_returncode": omit_proc.returncode,
            "actual_stderr_tail": omit_proc.stderr.strip().splitlines()[-1] if omit_proc.stderr.strip() else "",
            "actual_leftover_temp_entries": len(leftover_after_fail),
            "passed": True,
        })

        # 3. Child failure propagation: shadow `git` with a failing stub and assert non-zero propagation
        bad_bin = pathlib.Path(monitor_tmp) / "bad_bin"
        bad_bin.mkdir()
        fake_git = bad_bin / "git"
        fake_git.write_text("#!/bin/sh\necho 'simulated git failure' >&2\nexit 42\n", encoding="utf-8")
        fake_git.chmod(0o755)
        fail_env = dict(child_env)
        fail_env["PATH"] = f"{bad_bin}:{child_env.get('PATH', '')}"
        prop_proc = run_cmd([sys.executable, str(GUIDE_TEST_PATH)], REPO_ROOT, env=fail_env)
        assert prop_proc.returncode != 0, "Test MUST propagate child git failure as non-zero exit"
        assert "simulated git failure" in prop_proc.stderr or "CalledProcessError" in prop_proc.stderr
        checks.append({
            "name": "child_failure_propagates",
            "input": "python3 tests/guides/test_undoing_a_commit.py (with failing git child exit 42)",
            "expected": "non-zero exit propagating child failure",
            "actual_returncode": prop_proc.returncode,
            "actual_stderr_tail": prop_proc.stderr.strip().splitlines()[-1] if prop_proc.stderr.strip() else "",
            "passed": True,
        })

    # Also capture the state facts directly via imported run_all()
    sys.path.insert(0, str(GUIDE_TEST_PATH.parent))
    import test_undoing_a_commit  # noqa: E402

    state_summary = test_undoing_a_commit.run_all(omit_reset=False)
    checks.append({
        "name": "direct_state_assertions",
        "input": "test_undoing_a_commit.run_all(omit_reset=False)",
        "expected": "unstage_single_file count==5 and hard_reset_two_commits HEAD==C, topic==B",
        "actual": state_summary,
        "passed": True,
    })

    results = {
        "task_id": TASK_ID,
        "tool_versions": {"git": git_ver, "python": py_ver},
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
