"""Isolated integration tests for the Gitflow guide (gitflow.md)."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

AUTHOR_NAME = "Course Student"
AUTHOR_EMAIL = "student@example.invalid"


def run_git(env, cwd, *args, check=True):
    """Run a git command in cwd and propagate failures when check=True."""
    result = subprocess.run(
        ["git", *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        raise subprocess.CalledProcessError(
            result.returncode, ["git", *args], result.stdout, result.stderr
        )
    return result


def git_output(env, cwd, *args):
    """Return stripped stdout for a git command."""
    return run_git(env, cwd, *args).stdout.strip()


def run_gitflow_scenario(omit_decisive=False, tmp_tracker=None):
    """Execute the gitflow develop-branch sequence in an isolated temporary repo."""
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp = Path(tmp_str)
        if tmp_tracker is not None:
            tmp_tracker.append(tmp)

        work = tmp / "work"
        bare = tmp / "remote.git"
        cfg = tmp / "gitconfig"
        work.mkdir()

        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env["HOME"] = str(tmp)
        env["GIT_CONFIG_GLOBAL"] = str(cfg)
        env["GIT_CONFIG_NOSYSTEM"] = "1"

        run_git(env, tmp, "init", "--bare", "-b", "main", str(bare))
        run_git(env, work, "init", "-b", "main")
        run_git(env, work, "config", "--local", "user.name", AUTHOR_NAME)
        run_git(env, work, "config", "--local", "user.email", AUTHOR_EMAIL)

        def commit(message, index):
            commit_env = dict(env)
            timestamp = f"2026-01-01 00:00:0{index} +0000"
            commit_env["GIT_AUTHOR_DATE"] = timestamp
            commit_env["GIT_COMMITTER_DATE"] = timestamp
            run_git(commit_env, work, "commit", "-m", message)
            return git_output(env, work, "rev-parse", "HEAD")

        (work / "notes.txt").write_text("alpha\n", encoding="utf-8")
        run_git(env, work, "add", "notes.txt")
        commit_a = commit("A", 0)

        with open(work / "notes.txt", "a", encoding="utf-8") as handle:
            handle.write("beta\n")
        run_git(env, work, "add", "notes.txt")
        commit_b = commit("B", 1)
        run_git(env, work, "branch", "topic")

        (work / "todo.txt").write_text("one\n", encoding="utf-8")
        run_git(env, work, "add", "todo.txt")
        commit_c = commit("C", 2)

        remote_url = bare.as_uri()
        assert remote_url.startswith("file://"), remote_url
        run_git(env, work, "remote", "add", "origin", remote_url)
        run_git(env, work, "push", "origin", "main")

        # Decisive guide commands: create develop and push with upstream tracking.
        if not omit_decisive:
            run_git(env, work, "branch", "develop")
        run_git(env, work, "push", "-u", "origin", "develop")

        flow = run_git(env, work, "flow", "version", check=False)
        flow_available = flow.returncode == 0
        if flow_available:
            run_git(env, work, "flow", "init", "-d")
        else:
            assert "not a git command" in flow.stderr, flow.stderr

        assert git_output(env, work, "rev-parse", "develop") == commit_c
        assert git_output(env, work, "rev-parse", "main") == commit_c
        assert git_output(env, work, "rev-parse", "topic") == commit_b
        assert git_output(env, work, "rev-parse", "--abbrev-ref", "HEAD") == "main"
        assert git_output(env, bare, "rev-parse", "refs/heads/develop") == commit_c
        assert git_output(env, work, "config", "branch.develop.remote") == "origin"
        assert (
            git_output(env, work, "config", "branch.develop.merge")
            == "refs/heads/develop"
        )
        assert git_output(env, work, "rev-parse", "develop@{upstream}") == commit_c

        remote_refs = git_output(
            env, bare, "for-each-ref", "--format=%(refname)"
        ).splitlines()
        assert "refs/heads/develop" in remote_refs
        assert "refs/heads/main" in remote_refs
        assert "refs/heads/topic" not in remote_refs
        assert git_output(env, work, "status", "--porcelain") == ""

        state = {
            "commit_ids": {"A": commit_a, "B": commit_b, "C": commit_c},
            "remote_url": remote_url,
            "remote_refs": sorted(remote_refs),
            "upstream": {"remote": "origin", "merge": "refs/heads/develop"},
            "git_flow_init": (
                "ran"
                if flow_available
                else "skipped (git-flow extension not installed)"
            ),
        }
        return state, str(tmp)


class TestGitflowGuide(unittest.TestCase):
    """Integration checks for docs/additional-material/git_workflow_scenarios/gitflow.md."""

    def test_develop_branch_and_remote_tracking(self):
        state, tmpdir = run_gitflow_scenario(omit_decisive=False)
        self.assertFalse(Path(tmpdir).exists())
        self.assertEqual(
            state["remote_refs"], ["refs/heads/develop", "refs/heads/main"]
        )
        self.assertEqual(
            state["upstream"],
            {"remote": "origin", "merge": "refs/heads/develop"},
        )

    def test_omitting_decisive_command_fails_and_cleans_up(self):
        tracker = []
        with self.assertRaises(subprocess.CalledProcessError) as ctx:
            run_gitflow_scenario(omit_decisive=True, tmp_tracker=tracker)
        self.assertNotEqual(ctx.exception.returncode, 0)
        self.assertIn("src refspec develop does not match any", ctx.exception.stderr)
        self.assertEqual(len(tracker), 1)
        self.assertFalse(tracker[0].exists())


if __name__ == "__main__":
    if os.environ.get("R03_T056_OMIT") == "1":
        try:
            run_gitflow_scenario(omit_decisive=True)
        except subprocess.CalledProcessError as exc:
            sys.stderr.write(exc.stderr or "")
            sys.exit(exc.returncode)
        sys.exit(0)
    unittest.main()
