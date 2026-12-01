"""Verification runner for R03-T056 (gitflow guide integration check)."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

OUT = Path(__file__).resolve().parent
REPO_ROOT = OUT.parent.parent
sys.path.insert(0, str(REPO_ROOT))

from tests.guides.test_gitflow import TestGitflowGuide, run_gitflow_scenario  # noqa: E402


def main():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestGitflowGuide)
    test_result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not test_result.wasSuccessful():
        sys.exit(1)

    state, tmpdir = run_gitflow_scenario(omit_decisive=False)
    assert not Path(tmpdir).exists(), "temporary directory must be cleaned up"

    # Verify child-process non-zero exit propagation when the decisive command is omitted.
    menv = os.environ.copy()
    menv["R03_T056_OMIT"] = "1"
    mutation = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tests" / "guides" / "test_gitflow.py")],
        env=menv,
        capture_output=True,
        text=True,
    )
    assert mutation.returncode != 0, "check must fail when git branch develop is omitted"
    assert "src refspec develop does not match any" in mutation.stderr, mutation.stderr

    result = {
        "git_version": subprocess.run(
            ["git", "--version"], capture_output=True, text=True, check=True
        ).stdout.strip(),
        "inputs": {
            "commands": [
                "git branch develop",
                "git push -u origin develop",
                "git flow init",
            ]
        },
        "expected": {
            "develop_at": "C",
            "remote_develop_at": "C",
            "topic_at": "B",
            "upstream": state["upstream"],
        },
        "actual": state,
        "tmpdir_removed": True,
        "unittest": {
            "tests_run": test_result.testsRun,
            "failures": len(test_result.failures),
            "errors": len(test_result.errors),
        },
        "mutation": {
            "omitted": "git branch develop",
            "exit_code": mutation.returncode,
            "error": "src refspec develop does not match any",
        },
    }
    (OUT / "results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("All checks passed.")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
