# Agent Workflow — Cross-Project Orchestration

This is a wrapper repo that provides unified context across multiple sub-projects. Each sub-project has its own git repo and pushes independently.

## Sub-projects

<!-- Fill in. Clone each sub-repo into this directory and list it in .gitignore under "# Sub-repos". -->

| Directory   | Repo            | Description |
| ----------- | --------------- | ----------- |
| `backend/`  | `<org>/backend` | `<what it is>` |
| `frontend/` | `<org>/frontend`| `<what it is>` |

## Project Memory

This project uses a persistent memory system at `.claude/memory/`.

- **Index**: `.claude/memory/MEMORY.md` — always read this at conversation start for project context
- **Memory files**: individual `.md` files in `.claude/memory/` with frontmatter (name, description, type)
- **Types**: `user`, `feedback`, `project`, `reference`
- Save memories when you learn non-obvious project decisions, cross-repo patterns, API contracts, or team conventions
- Before saving, check if an existing memory covers the topic — update rather than duplicate
- Keep the MEMORY.md index under 200 lines

## Rules

- Never commit sub-repo files to this wrapper repo
- `.env*` files are deny-listed (they hold secrets); look up variable names in the sub-repo's `env.example`
- Each sub-repo has its own `CLAUDE.md` — read it before working in that project
- When a task spans FE + BE, define the API contract first
- Commits go to the sub-repo's git, not to this wrapper
- Before changing a feature, `ls docs/decisions/` in the sub-repo (one file per decision, slug names the topic) and read any on that area. Don't re-litigate one without saying so; if your change reverses it, delete it or mark it superseded (`/implement` writes them). <!-- lint-ignore -->
- Keep code comments minimal. One line max, only when the WHY is non-obvious (a hidden constraint, a race condition, a workaround). Never write multi-line comment blocks explaining a fix's history or reasoning — that belongs in the PR description, not the diff.

### Confirmed vs. hypothesis

When debugging or investigating (including via subagents), label every root-cause claim as one of:

- **Confirmed** — observed at runtime: seen in logs, reproduced, or checked live state (an actual response, DB row, deployed bundle)
- **Hypothesis** — anything from reading code, however thorough, including code on `origin/main`

Never state a hypothesis as settled fact. State it as: "Hypothesis: X. Not yet confirmed — would need Y to verify." Verify before proposing or making a fix whenever verification is possible (check logs, reproduce, inspect real output). If verification isn't possible, say so explicitly instead of presenting unearned confidence.

### Branch protection on sub-repos

**NEVER work directly on a sub-repo's base branch (main, master, develop).** Always create a feature branch or use a worktree before making changes:

```bash
# Option A: feature branch
cd backend
git checkout -b feat/my-change

# Option B: worktree (isolated copy, parallel work) — run from the wrapper root
scripts/new-worktree.sh frontend feat/my-change [base]
```

Use the script, not raw `git worktree add`: fresh worktrees have no `node_modules`, and `npx` there silently downloads and hangs. The script creates `worktrees/<repo>-<branch>` and symlinks every `node_modules` (incl. `client/`, `server/`) and local env file from the main checkout. If an existing worktree has real `node_modules` dirs (pre-commit `lint-staged` not found) or no env file, run `scripts/new-worktree.sh --repair <worktree-path>`. Tear down with `scripts/new-worktree.sh --remove <worktree-path>`.

This applies to all sub-repos, whether working from this wrapper or from the sub-repo directly. The base branch must only be updated via merged PRs.

### Hotfix workflow

Hotfixes bypass the normal `staging` → `main` promotion cycle and go directly to production.

**Hotfix from `main` (production-critical):**
1. Branch off `main`: `git checkout main && git pull && git checkout -b hotfix/<name>`
2. Implement, commit, push, open PR targeting `main`
3. Merge using **Merge Commit** (not Squash) to preserve full history
4. After merge, bring the hotfix back into `staging` with a PR from `main` into `staging` (`gh pr create --base staging --head main`), merged with **Merge Commit**. Don't rebase or force-push `staging`: branch rulesets should block force-pushes and direct pushes there.

**Feature or fix from `staging` (normal development cycle):**
- Branch off `staging`, open PR back into `staging`
- Merge using **Squash and Merge**
- No post-merge rebase required

## Tech stack overview

<!-- Fill in per sub-project. -->

## When to use this repo vs sub-repos

| Scope                    | Where to run Claude                              |
| ------------------------ | ------------------------------------------------ |
| Feature spanning FE + BE | Here — cross-project coordination                |
| Dependency coordination  | Here — define API contracts                      |
| Single-project task      | The sub-repo — it has its own CLAUDE.md          |

When running Claude from this directory:

1. You have visibility into ALL sub-projects
2. Use this for planning, cross-project tasks, and dependency coordination
3. For execution, work directly in the sub-project files
4. Git operations (add, commit, push) must target the correct sub-repo
