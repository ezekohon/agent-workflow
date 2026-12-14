import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from lint_skill_refs import lint  # noqa: E402


class LintSkillRefsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        subprocess.run(["git", "init", "-q", self.root], check=True)
        self.write(".claude/skills/verify/SKILL.md", "ok\n")
        self.write("docs/WORKFLOW.md", "ok\n")
        self.write(".github/workflows/lint-skills.yml", "on: push\n")
        self.write(".gitignore", "# Sub-repos\nfrontend/\n")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        subprocess.run(["git", "-C", self.root, "add", rel], check=True)

    def errors_for(self, text):
        self.write("docs/SKILLS.md", text)
        return lint(self.root)

    def test_valid_references_pass(self):
        self.assertEqual(self.errors_for(
            "Run `/verify` or /verify, see [flow](WORKFLOW.md) and `docs/WORKFLOW.md`.\n"
            "```\n/verify\n```\n"
        ), [])

    def test_unknown_skill(self):
        self.assertEqual(len(self.errors_for("Run /branch-from-staging first.\n")), 1)
        self.assertEqual(len(self.errors_for("```\n/branch-from-staging\n```\n")), 1)

    def test_missing_wrapper_path_and_link(self):
        errs = self.errors_for("See `docs/NOPE.md` and [x](../.claude/skills/gone/SKILL.md).\n")
        self.assertEqual(len(errs), 2)

    def test_uncloned_subrepo_and_examples_are_skipped(self):
        self.assertEqual(self.errors_for(
            "`frontend/client/x.ts`, `.claude/skills/<name>/SKILL.md`, `POST /health`, a/b/c\n"
            "```md\n[REF](REFERENCE.md)\n```\n"
            "`new-repo/` <!-- lint-ignore -->\n"
            "Backend deploys via `.github/workflows/deploy-ecs.yml`.\n"
        ), [])


if __name__ == "__main__":
    unittest.main()
