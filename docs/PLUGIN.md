# Install as a Claude Code plugin

This repo is also a plugin marketplace. Installing the `agent-workflow` plugin at user scope makes every skill in [SKILLS.md](SKILLS.md) available in **any** project you open with Claude Code, plus the `guard_git.py` hook (blocks commits/pushes on base branches, AI attribution, and `.env` access).

## Install

From GitHub (once this repo is pushed):

```
/plugin marketplace add ezekohon/agent-workflow
/plugin install agent-workflow@agent-workflow
```

From a local clone:

```bash
claude plugin marketplace add /path/to/agent-workflow
claude plugin install agent-workflow@agent-workflow
```

User scope is the default, so it loads on every session start in every project. Update with `claude plugin marketplace update agent-workflow`.

To pin it for a whole team, add it to a project's `.claude/settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "agent-workflow": { "source": { "source": "github", "repo": "ezekohon/agent-workflow" } }
  },
  "enabledPlugins": { "agent-workflow@agent-workflow": true }
}
```

## What you get

- All skills from `.claude/skills/`, namespaced `agent-workflow:<skill>` (e.g. `/agent-workflow:ship-it`; `/ship-it` also works when no other skill has that name). Catalog and flows: [SKILLS.md](SKILLS.md), [WORKFLOW.md](WORKFLOW.md).
- `PreToolUse(Bash)` hook: `.claude/hooks/guard_git.py`.

Not included: the wrapper-only `session_pull.sh` hook, permissions, and the Linear MCP server. Connect Linear yourself (`/mcp`) for the ticket and handoff skills.

## Outside the wrapper

The skills assume the wrapper layout (sub-repos as folders, `staging`/`main` base branches, Linear tickets, `gh` for PRs). In a single-repo project, the repo root is the "sub-repo". `/implement` creates worktrees under `worktrees/` in the directory Claude runs from; add `worktrees/` to that repo's `.gitignore`.

## Inside this wrapper

The skills already load as project skills here. Don't also enable the plugin in this folder, or every skill shows twice.

## Maintaining

Skills and scripts reference each other via `${CLAUDE_SKILL_DIR}`, so the same files work as project skills and as plugin skills. Keep that when adding script calls. Bump `version` in `.claude-plugin/plugin.json` on release, then check with `claude plugin validate .`.
