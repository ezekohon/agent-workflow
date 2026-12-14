# Agent Workflow — Skills Guide

How the Claude Code **skills** in this repo work, what each one does, and how to add your own.

To use these skills outside this repo, install them as a plugin: [PLUGIN.md](PLUGIN.md).

## What is a skill?

A skill is a packaged instruction set that Claude loads on demand. It lives in `.claude/skills/<name>/SKILL.md`. Each skill has YAML frontmatter (`name`, `description`) followed by Markdown instructions Claude follows when the skill runs.

Two ways a skill runs:

1. **Explicit** — you type `/<skill-name>` (e.g. `/ship-it`).
2. **Auto-trigger** — Claude reads the `description` of every available skill and invokes the matching one when your request fits, even without the slash command. This is why descriptions list trigger phrases like *"write the PR body"*.

Keep `description` precise: it is the only thing Claude sees when deciding whether to auto-trigger. Vague descriptions = missed or wrong triggers.

### Anatomy

```
.claude/skills/
└── my-skill/
    └── SKILL.md        # frontmatter + instructions (required)
```

```yaml
---
name: my-skill
description: Does X. Use when the user says "...".
argument-hint: "optional hint shown in the UI"   # optional
---

# Instructions Claude follows when this skill runs
```

A skill folder may also bundle reference files or scripts the instructions point to (progressive disclosure — the big content only loads when needed).

## Skills in this repo

### Plan & investigate

| Skill | Invoke | What it does |
| --- | --- | --- |
| `investigate` | `/investigate <ticket>` | Researches a Linear ticket (bug or feature) against the codebase and produces a plan of action. Writes no code. |
| `write-a-ticket` | `/write-a-ticket <ticket-or-idea>` | Writes a new Linear ticket, or rewrites a vague one, with a user story, Gherkin acceptance criteria, and codebase-grounded context. |
| `write-a-prd` | `/write-a-prd` | Interviews you, explores the codebase, sketches deep modules, then writes a PRD and submits it as a Linear/GitHub issue. |
| `grill-me` | `/grill-me` | Interviews you relentlessly about a plan/design, one question at a time, to stress-test it before building. |

### Build

| Skill | Invoke | What it does |
| --- | --- | --- |
| `implement` | `/implement` | Implements work from a spec or set of tickets. First branches off `origin/staging` in each touched sub-repo if you're on a base branch (keeps an existing feature branch; stops on a dirty base branch). Uses `/tdd` at pre-agreed seams and grep-first, targeted file reads to keep token use down. Manual invocation only (never auto-triggers). |
| `tdd` | `/tdd` | Test-driven development: red-green-refactor, integration tests first. Bundles `tests.md` and `mocking.md` guidance. |
| `test-coverage` | `/test-coverage <target>` | Checks whether a function/component/feature has test coverage and writes the missing unit and/or integration tests. |

### Review & verify

| Skill | Invoke | What it does |
| --- | --- | --- |
| `code-review` | `/code-review <fixed-point \| pr-url>` | Multi-axis review of the diff since a fixed point (commit/branch/tag/merge-base) or of a GitHub PR: **Standards** (follows the repo's coding standards?), **Spec** (matches the originating issue/PRD?) and **Impact** (blast radius on other callers/features; skipped when the touched code is unshared), plus two gated axes: **Bugs** (logic hunt done without the spec; skipped when no executable logic changed) and **UI** (design-system, theme, state and a11y conformance; skipped when no client UI changed). Runs the axes as parallel sub-agents, then reports side by side. `/implement` runs it at the end; invoke by hand only after later edits or to review a PR. |
| `review-pr` | `/review-pr <pr> [owner/repo]` | Alias for `code-review` in PR mode: shows a severity-tagged draft locally, and pushes it as a **pending** (never submitted) review only after approval. |
| `impact-analysis` | `/impact-analysis` | Read-only blast-radius investigation of a change made in the session or a teammate's PR/branch: finds other callers/features sharing the touched function, state, or timing, and reports what else could break. `/code-review` already runs it as its Impact axis; use standalone for an impact-only check. |
| `qa-test-plan` | `/qa-test-plan [pr]` | Turns a PR (or the current branch diff) into a manual in-app QA checklist across three axes: **regression**, **new behavior**, and **side effects**. Output only; the human runs the tests. |
| `verify` | `/verify [scope]` | Final pre-push check: runs lint/typecheck (client: full `npm run lint` + `type-check`) + a security-review subagent, then tests alone, then gives one pass/blockers verdict and records it for the `/ship-it` gate. `/ship-it` runs it automatically; invoke by hand only for an early signal. Read-only on git. |
| `thermo-nuclear-code-quality-review` | `/thermo-nuclear-code-quality-review` | Extremely strict maintainability audit of the current branch's changes: hunts giant files, spaghetti conditionals, and weak abstractions, and pushes ambitious behavior-preserving restructures ("code judo"). |

### Ship

| Skill | Invoke | What it does |
| --- | --- | --- |
| `ship-it` | `/ship-it` | Runs the full release flow in one shot on the current feature branch: verify gate (runs `/verify` if it hasn't passed on this exact code) → commit (generated conventional-commit message) → push → open PR with a `/pr`-written body (base `staging` + Squash by default; `main` + Merge Commit only on explicit hotfix) → Linear QA handoff. **Refuses** to push to a base branch (`main`/`master`/`staging`/`develop`) and does not create the branch. |
| `pr` | `/pr [PR]` | Writes a reviewer-friendly PR body: visual Summary (via `show-me` menu), before/after Evidence, Merge Danger (one-way/two-way door + blast radius), merge-strategy + `Resolves` footer. Edits an existing PR only after confirmation. |

### Linear handoffs

| Skill | Invoke | What it does |
| --- | --- | --- |
| `linear-qa-handoff` | `/linear-qa-handoff` | Posts a QA-focused comment to the Linear ticket linked to a fresh PR. Resolves the ticket from branch name → PR title → PR body → asks. Auto-runs right after a PR is created. |
| `linear-endpoint-handoff` | `/linear-endpoint-handoff` | Posts an API-reference comment for a new/changed HTTP endpoint (path, params, example request/response, error codes) to its Linear ticket. |

### Meta

| Skill | Invoke | What it does |
| --- | --- | --- |
| `show-me` | `/show-me` | Explains the current topic visually: pseudocode, call/component/file trees, Mermaid, diffs, or one focused HTML page. Manual-only (`disable-model-invocation`). |
| `handoff` | `/handoff [focus]` | Compacts the current conversation into a handoff doc (saved to OS temp dir) so a fresh agent can continue. |
| `write-a-skill` | `/write-a-skill` | Scaffolds a new skill with correct structure and progressive disclosure. |

## Typical flows

**Ship a change**
```
# Already on a feature branch with your changes:
/ship-it                               # verify gate → commit → push → PR (base staging) → Linear QA handoff
/pr 123                                # rewrite an existing PR's body (asks before editing)

```

**Plan a feature**
```
/write-a-prd                           # interview → modules → Linear issue
/grill-me                              # stress-test the plan before coding
```

**Ticket to PR**
```
/investigate PROJ-1234                   # plan, no code
/implement PROJ-1234                     # branch off staging, build from the plan/ticket
/qa-test-plan                          # manual QA checklist for the diff
/ship-it                               # verify gate → commit → push → PR → Linear handoff
```

**Review changes**
```
/code-review main                      # Standards + Spec + Impact (+ Bugs, UI when relevant) vs main, side by side
/impact-analysis                       # impact axis only: what else could break
/thermo-nuclear-code-quality-review    # harsh maintainability audit of the branch
```

## Adding a skill

1. Run `/write-a-skill` (recommended) — or hand-create `.claude/skills/<name>/SKILL.md`.
2. Frontmatter `name` must match the folder name; write a `description` with explicit trigger phrases.
3. Keep `SKILL.md` lean; push long reference material into separate bundled files the instructions link to.
4. Commit it. Skills are shared with everyone working in this repo.

## Gotchas

- **Scope of repo rules applies.** Skills like `ship-it` enforce the "never work on a base branch" rule (see `CLAUDE.md`). Don't bypass them.
- **Auto-trigger depends on the description.** If a skill never fires when expected, tighten its `description`.
- **Skills run in *this* wrapper repo's context** — they have visibility across every sub-repo listed in `CLAUDE.md`. Git operations inside a skill must target the correct sub-repo.
