import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
from artifacts import main  # noqa: E402


def git(repo, *args):
    subprocess.run(["git", "-C", repo, "-c", "user.email=t@t", "-c", "user.name=t", *args],
                   check=True, capture_output=True)


class ArtifactsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = os.path.join(self.tmp.name, "repo")
        git(self.tmp.name, "init", "-q", "-b", "main", self.repo)
        self.edit("a.txt", "one\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "init")
        git(self.repo, "checkout", "-qb", "feat/PROJ-1234-thing")

    def tearDown(self):
        self.tmp.cleanup()

    def edit(self, name, text):
        with open(os.path.join(self.repo, name), "w") as f:
            f.write(text)

    def run_cmd(self, *args, stdin=""):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err), mock.patch("sys.stdin", io.StringIO(stdin)):
            code = main([*args, "--repo", self.repo])
        return code, out.getvalue() + err.getvalue()

    def test_dir_keyed_by_ticket_in_git_common_dir(self):
        code, out = self.run_cmd("dir")
        self.assertEqual(code, 0)
        self.assertTrue(out.strip().endswith(os.path.join(".git", "agent", "PROJ-1234")))

    def test_dir_shared_with_worktree(self):
        wt = os.path.join(self.tmp.name, "wt")
        git(self.repo, "worktree", "add", "-q", wt, "-b", "feat/PROJ-1234-wt")
        _, main_dir = self.run_cmd("dir")
        out = io.StringIO()
        with redirect_stdout(out):
            main(["dir", "--repo", wt])
        self.assertEqual(os.path.realpath(out.getvalue().strip()), os.path.realpath(main_dir.strip()))

    def test_gate_needs_verify_when_missing(self):
        code, out = self.run_cmd("gate")
        self.assertEqual(code, 1)
        self.assertIn("NEEDS VERIFY", out)

    def test_gate_blocks_on_blockers_for_same_tree(self):
        self.run_cmd("record-verify", "--verdict", "BLOCKERS", stdin="report")
        self.assertEqual(self.run_cmd("gate")[0], 2)

    def test_gate_reverifies_after_fixing_blockers(self):
        self.run_cmd("record-verify", "--verdict", "BLOCKERS")
        self.edit("a.txt", "fixed\n")
        self.assertEqual(self.run_cmd("gate")[0], 1)

    def test_gate_passes_and_survives_commit(self):
        self.edit("a.txt", "two\n")
        self.edit("new.txt", "untracked\n")
        self.run_cmd("record-verify", "--verdict", "PASS", stdin="## Verify report")
        self.assertEqual(self.run_cmd("gate")[0], 0)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "ship")
        self.assertEqual(self.run_cmd("gate")[0], 0)

    def test_gate_blocks_after_further_edit(self):
        self.edit("a.txt", "two\n")
        self.run_cmd("record-verify", "--verdict", "PASS")
        self.edit("a.txt", "three\n")
        code, out = self.run_cmd("gate")
        self.assertEqual(code, 1)
        self.assertIn("NEEDS VERIFY", out)


if __name__ == "__main__":
    unittest.main()
