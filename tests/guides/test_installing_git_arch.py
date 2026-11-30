#!/usr/bin/env python3
"""
Integration test for Guide: Installing Git on Arch Linux
(docs/additional-material/git_workflow_scenarios/installing-git-arch.md)
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest


class TestInstallingGitArch(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp(prefix="git_arch_test_")
        self.fake_home = os.path.join(self.test_dir, "home")
        self.repo_dir = os.path.join(self.test_dir, "repo")
        os.makedirs(self.fake_home, exist_ok=True)
        os.makedirs(self.repo_dir, exist_ok=True)

        self.isolated_env = os.environ.copy()
        self.isolated_env["HOME"] = self.fake_home
        # Remove any override env vars to test config isolation
        for var in ["GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL"]:
            self.isolated_env.pop(var, None)

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def run_git(self, args, cwd=None, check=True):
        if cwd is None:
            cwd = self.repo_dir
        return subprocess.run(
            ["git"] + args,
            cwd=cwd,
            env=self.isolated_env,
            capture_output=True,
            text=True,
            check=check,
        )

    def test_01_git_version_available(self):
        """Assert git --version runs and reports valid version string."""
        res = self.run_git(["--version"], cwd=self.test_dir)
        self.assertEqual(res.returncode, 0)
        self.assertIn("git version", res.stdout)

    def test_02_configure_user_credentials(self):
        """Assert user.name and user.email global configs are correctly written."""
        test_name = "Arch User"
        test_email = "archuser@example.invalid"

        self.run_git(["config", "--global", "user.name", test_name])
        self.run_git(["config", "--global", "user.email", test_email])

        name_out = self.run_git(["config", "--global", "user.name"]).stdout.strip()
        email_out = self.run_git(["config", "--global", "user.email"]).stdout.strip()

        self.assertEqual(name_out, test_name)
        self.assertEqual(email_out, test_email)

    def test_03_commit_with_configured_identity(self):
        """Assert that Git commits successfully embed configured author identity."""
        self.run_git(["config", "--global", "user.name", "Course Student"])
        self.run_git(["config", "--global", "user.email", "student@example.invalid"])

        self.run_git(["init", "-b", "main"])
        sample_file = os.path.join(self.repo_dir, "test.txt")
        with open(sample_file, "w", encoding="utf-8") as f:
            f.write("hello\n")
        self.run_git(["add", "test.txt"])
        self.run_git(["commit", "-m", "Initial commit"])

        author = self.run_git(["log", "-1", "--format=%an <%ae>"]).stdout.strip()
        self.assertEqual(author, "Course Student <student@example.invalid>")

    def test_04_fails_when_config_omitted(self):
        """Assert that without decisive user identity, commit creation in empty env fails or lacks config."""
        empty_home = os.path.join(self.test_dir, "empty_home")
        os.makedirs(empty_home, exist_ok=True)
        env = self.isolated_env.copy()
        env["HOME"] = empty_home

        # user.name should not be configured
        res = subprocess.run(
            ["git", "config", "--global", "user.name"],
            cwd=self.test_dir,
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(res.returncode, 0)


if __name__ == "__main__":
    unittest.main()
