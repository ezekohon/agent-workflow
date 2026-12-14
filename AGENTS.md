# Agent Workflow — Cross-Project Orchestration

This is a wrapper repo that provides unified context across multiple sub-projects. Each sub-project has its own git repo and pushes independently.

## Sub-projects

<!-- Fill in. Clone each sub-repo into this directory and list it in .gitignore under "# Sub-repos". -->

| Directory   | Repo            | Description |
| ----------- | --------------- | ----------- |
| `backend/`  | `<org>/backend` | `<what it is>` |
| `frontend/` | `<org>/frontend`| `<what it is>` |

## Project Memory

This project uses a persistent memory system at `.Codex/memory/`.

- **Index**: `.Codex/memory/MEMORY.md` — always read this at conversation start for project context
- **Memory files**: individual `.md` files in `.Codex/memory/` with frontmatter (name, description, type)
- **Types**: `user`, `feedback`, `project`, `reference`
- Save memories when you learn non-obvious project decisions, cross-repo patterns, API contracts, or team conventions
- Before saving, check if an existing memory covers the topic — update rather than duplicate
- Keep the MEMORY.md index under 200 lines

## Rules

- Never commit sub-repo files to this wrapper repo
- Each sub-repo has its own `AGENTS.md` — read it before working in that project
- When a task spans FE + BE, define the API contract first
- Commits go to the sub-repo's git, not to this wrapper

### Branch protection on sub-repos

**NEVER work directly on a sub-repo's base branch (main, master, develop).** Always create a feature branch or use a worktree before making changes:

```bash
# Option A: feature branch
cd backend
git checkout -b feat/my-change

# Option B: worktree (isolated copy, parallel work)
git worktree add ../backend-feat feat/my-change
```

This applies to all sub-repos, whether working from this wrapper or from the sub-repo directly. The base branch must only be updated via merged PRs.

## Tech stack overview

<!-- Fill in per sub-project. -->

## When to use this repo vs sub-repos

| Scope                    | Where to run Codex                               |
| ------------------------ | ------------------------------------------------ |
| Feature spanning FE + BE | Here — cross-project coordination                |
| Dependency coordination  | Here — define API contracts                      |
| Single-project task      | The sub-repo — it has its own AGENTS.md          |

When running Codex from this directory:

1. You have visibility into ALL sub-projects
2. Use this for planning, cross-project tasks, and dependency coordination
3. For execution, work directly in the sub-project files
4. Git operations (add, commit, push) must target the correct sub-repo
