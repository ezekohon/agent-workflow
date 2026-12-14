import json
import os
import subprocess
import sys
import tempfile
import unittest

HOOK = os.path.join(os.path.dirname(__file__), "guard_git.py")


def run_hook(command, cwd, session=None):
    payload = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": cwd, "session_id": session}
    p = subprocess.run([sys.executable, HOOK], input=json.dumps(payload), capture_output=True, text=True)
    return p.returncode, p.stderr


def make_repo(path, branch):
    os.makedirs(path)
    subprocess.run(["git", "init", "-q", "-b", branch, path], check=True)


class GuardGitTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        make_repo(os.path.join(self.root, "sub-main"), "main")
        make_repo(os.path.join(self.root, "sub-feat"), "feat/PROJ-1234-x")

    def tearDown(self):
        self.tmp.cleanup()

    def assertBlocked(self, cmd, cwd=None, contains=""):
        code, err = run_hook(cmd, cwd or self.root)
        self.assertEqual(code, 2, f"expected block: {cmd}")
        self.assertIn(contains, err)

    def assertAllowed(self, cmd, cwd=None):
        code, err = run_hook(cmd, cwd or self.root)
        self.assertEqual(code, 0, f"expected allow: {cmd}\n{err}")

    def test_commit_and_push_on_base_branches_blocked(self):
        for branch in ("main", "master", "staging", "develop"):
            repo = os.path.join(self.root, f"b-{branch}")
            make_repo(repo, branch)
            self.assertBlocked("git commit -m 'x'", cwd=repo, contains="branch first")
            self.assertBlocked("git push", cwd=repo, contains="branch first")

    def test_cd_and_dash_c_resolve_target_repo(self):
        self.assertBlocked("cd sub-main && git add -A && git commit -m 'x'")
        self.assertBlocked("git -C sub-main push")
        self.assertAllowed("cd sub-feat && git commit -m 'x' && git push -u origin HEAD")
        self.assertAllowed("git -C sub-feat commit -m 'x'")

    def test_commit_on_feature_branch_allowed(self):
        self.assertAllowed("git commit -m 'feat: x'", cwd=os.path.join(self.root, "sub-feat"))

    def test_explicit_push_to_base_ref_blocked(self):
        self.assertBlocked("cd sub-feat && git push origin HEAD:main")
        self.assertBlocked("cd sub-feat && git push origin staging")

    def test_non_mutating_git_on_base_branch_allowed(self):
        self.assertAllowed("cd sub-main && git status && git log --oneline -3 && git pull")

    def test_heredoc_body_mentioning_push_not_treated_as_command(self):
        cmd = (
            "cd sub-feat && gh pr create --body \"$(cat <<'EOF'\n"
            "Post-merge:\n    git push origin staging\nEOF\n)\""
        )
        self.assertAllowed(cmd)

    def test_attribution_in_commit_blocked(self):
        feat = os.path.join(self.root, "sub-feat")
        self.assertBlocked("git commit -m 'x\n\nCo-Authored-By: Claude <noreply@anthropic.com>'", cwd=feat, contains="attribution")
        self.assertBlocked("git commit -m \"$(cat <<'EOF'\nx\n\nco-authored-by: claude opus\nEOF\n)\"", cwd=feat)
        self.assertBlocked("git commit -m 'x\n\nGenerated with some tool'", cwd=feat, contains="attribution")

    def test_attribution_in_message_file_blocked(self):
        feat = os.path.join(self.root, "sub-feat")
        msg = os.path.join(self.root, "msg.txt")
        with open(msg, "w") as f:
            f.write("x\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n")
        self.assertBlocked(f"git commit -F {msg}", cwd=feat, contains="attribution")
        self.assertBlocked(f"gh pr create --title x --body-file {msg}", contains="attribution")

    def test_attribution_in_pr_body_blocked(self):
        self.assertBlocked(
            "gh pr create --title x --body 'Summary\n\n🤖 Generated with [Claude Code](https://claude.com/claude-code)'",
            contains="attribution",
        )
        self.assertBlocked("gh pr edit 12 --body 'x Generated with [Claude Code]'")

    def test_clean_pr_body_allowed(self):
        self.assertAllowed("gh pr create --title x --body 'Summary of change'")

    def test_env_file_access_blocked(self):
        for cmd in (
            "cat .env",
            "rg -n DATABASE backend/.env",
            "cat<.env",
            "sed -n 1,5p /abs/path/.env.local",
            "source '.env'",
            "x=$(cat .env)",
            "docker run --env-file=.env img",
            "ls && head -3 frontend/client/.env.test | cut -c1-9",
        ):
            self.assertBlocked(cmd, contains="env.example")

    def test_env_mentions_allowed(self):
        self.assertAllowed("gh pr create --title 'chore: deny agent reads of .env files' --body x")
        self.assertAllowed("rg 'import.meta.env' src")
        self.assertAllowed("rg -n 'process.env.API_URL' src")
        self.assertAllowed("head -3 backend/env.example")
        self.assertAllowed("cat frontend/client/.env.example")
        self.assertAllowed("ls .venv/bin")
        self.assertAllowed("cat > body.md <<'EOF'\nnever cat .env here\nEOF")

    def test_unrelated_commands_allowed(self):
        self.assertAllowed("grep -rn 'Generated with' docs/")
        self.assertAllowed("ls -la")


class PinnedBranchTest(unittest.TestCase):
    def test_blocks_commit_after_branch_switched_under_session(self):
        with tempfile.TemporaryDirectory() as root:
            repo = os.path.join(root, "r")
            make_repo(repo, "feat/PROJ-1-a")
            subprocess.run(["git", "-C", repo, "-c", "user.email=t@t", "-c", "user.name=t",
                            "commit", "-q", "--allow-empty", "-m", "i"], check=True)
            script = os.path.join(os.path.dirname(__file__), "..", "scripts", "artifacts.py")
            subprocess.run([sys.executable, script, "record-branch", "--repo", repo, "--ticket", "PROJ-1"],
                           check=True, capture_output=True, env={**os.environ, "CLAUDE_CODE_SESSION_ID": "s1"})
            self.assertEqual(run_hook("git commit -m x", repo, "s1")[0], 0)
            subprocess.run(["git", "-C", repo, "checkout", "-qb", "feat/PROJ-2-b"], check=True)
            code, err = run_hook("git commit -m x", repo, "s1")
            self.assertEqual(code, 2)
            self.assertIn("feat/PROJ-1-a", err)
            self.assertEqual(run_hook("git commit -m x", repo, "other-session")[0], 0)
            self.assertEqual(run_hook("git push", repo, "s1")[0], 0)


if __name__ == "__main__":
    unittest.main()
