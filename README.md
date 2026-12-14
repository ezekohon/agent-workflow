# Agent Workflow

A project-agnostic multi-repo agent workflow for Claude Code: skills, hooks, and scripts that take a ticket from "someone noticed it" to "PR open + ready for QA". See [docs/WORKFLOW.md](docs/WORKFLOW.md) for the flow and [docs/SKILLS.md](docs/SKILLS.md) for the skill catalog.

**Use the skills in any project:** install the plugin with `/plugin install agent-workflow --marketplace ezekohon/agent-workflow`. See [docs/PLUGIN.md](docs/PLUGIN.md).

## What is this repo?

A wrapper repo. Your projects live in separate git repos cloned inside it; this repo holds the shared agent context so work that spans several repos has one place to plan and coordinate. It does NOT contain application code. It only tracks:
- Shared context (CLAUDE.md, API contracts)
- Agent config: `.claude/` (skills, hooks, scripts, permissions, memory)
- Documentation about how the pieces fit together

## Structure

```
agent-workflow/
├── .claude/           ← skills, hooks, scripts, permissions, memory
├── .github/           ← CI that lints skills
├── docs/              ← WORKFLOW.md, SKILLS.md
├── scripts/           ← new-worktree.sh
├── CLAUDE.md          ← context for Claude across all projects
├── AGENTS.md          ← same, for Codex
│
├── <sub-repo-a>/      ← its own git repo (gitignored here)
└── <sub-repo-b>/
```

## Setup

1. Clone each project inside this directory.
2. List each one under `# Sub-repos` in `.gitignore`.
3. Fill in the sub-projects table and tech stack in `CLAUDE.md` / `AGENTS.md`.
4. Adjust `.claude/settings.json` (permissions, MCP servers) to your tooling. The workflow assumes Linear for tickets and GitHub (`gh`) for PRs, with `staging` and `main` as base branches.

## Getting started

When you open Claude Code from this directory, it can see and edit files in all sub-projects. Use it to plan cross-cutting changes, define API contracts, and coordinate dependencies.

### Single-repo work (from the sub-project)

Each sub-project has its own `CLAUDE.md`. Just `cd` into it and work normally.

## Git workflow

This is the most important thing to understand: **there are multiple git repos in play**.

### Commits go to the right repo

```bash
# Code changes in the backend
cd backend
git add -A && git commit -m "feat: add new endpoint"
git push

# Code changes in the frontend
cd frontend
git add -A && git commit -m "fix: form validation"
git push

# Context/docs changes in the wrapper
cd /path/to/agent-workflow   # the root
git add -A && git commit -m "docs: update sub-project notes"
git push
```

### What gets committed where

| File location | Committed to |
|---|---|
| `agent-workflow/CLAUDE.md` | `agent-workflow` repo |
| `<sub-repo>/*` | that sub-repo's own repo |

### Branches

Each sub-repo manages its own branches independently. The wrapper repo stays on `main` — it's just context, not code.

### Hotfix workflow

Hotfixes are critical fixes that must reach production immediately, bypassing the normal `staging` → `main` promotion cycle.

**Branch origin determines merge strategy:**

| Work type | Branch origin | Merge strategy | Post-merge action |
|---|---|---|---|
| Hotfix | `main` | Merge Commit | `main` → `staging` PR (Merge Commit) |
| Feature / Fix | `staging` | Squash and Merge | — |

#### Hotfix from `main` (recommended for production-critical fixes)

```bash
# 1. Branch off main
git checkout main && git pull
git checkout -b hotfix/my-fix

# 2. Implement and push
git add -A && git commit -m "fix: <description>"
git push -u origin hotfix/my-fix

# 3. Open PR targeting main — use "Merge Commit" (not Squash)
gh pr create --base main --title "fix: <description>"

# 4. After the PR is merged, bring the hotfix back into staging with a PR
#    from main into staging, and merge it with "Merge Commit" too
gh pr create --base staging --head main --title "chore: back-merge hotfix <description> into staging"
```

Don't rebase or force-push `staging` to sync it: branch rulesets should block force-pushes and direct pushes there.

> **Why Merge Commit?** Preserves the full hotfix history on `main`, and the `main` → `staging` back-merge keeps both branches' history intact and traceable.

#### Feature or fix from `staging`

For regular features and non-critical fixes that follow the normal promotion cycle, branch from `staging` and use **Squash and Merge** when merging the PR back into `staging`. No post-merge rebase is required.

## Claude context map

What Claude sees depending on where you run it:

```
Run Claude from the wrapper:   sees every sub-repo, uses wrapper CLAUDE.md + .claude/
Run Claude from a sub-repo:    sees only that repo, uses its own CLAUDE.md
```

## Adding a new sub-project

1. Clone it inside this directory:
   ```bash
   git clone git@github.com:<org>/<repo>.git
   ```
2. Add `<repo>/` to `.gitignore` under `# Sub-repos`
3. Add it to the sub-projects table in `CLAUDE.md` and `AGENTS.md`
4. Commit the `.gitignore` and docs changes to this repo
