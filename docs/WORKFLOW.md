# Ticket Workflow

How we take a bug or feature request from "someone noticed it" to "PR open + ready for QA". Every step is a skill in `.claude/skills/` — see [SKILLS.md](SKILLS.md) for the full catalog.

```
Bug / feature request
  └─ /write-a-ticket "<problem>"   (no ticket yet → create it first)
Existing Linear issue
  └─ /write-a-ticket PROJ-1234       (only if the ticket is vague)
      └─ /investigate PROJ-1234      (plan mode, read-only)
          └─ /implement             (branches off staging, ends with /code-review)
              └─ /ship-it              (runs /verify first) → PR + Linear QA handoff
                  └─ /qa-test-plan  (optional, deeper manual plan)
```

---

## Part 1 — Solving an issue

### 1. Get a workable ticket

Every piece of work starts from a Linear ticket. A ticket is workable when it has a clear story, concrete Gherkin acceptance criteria, and no open product questions.

**No ticket yet** (you found a bug, or someone asked for a feature) → create one first, describing the problem as you see it:

```
/write-a-ticket "Legend doesn't update after toggling a layer in the Layers panel"
```

Paste whatever you have: the symptom, steps to reproduce, error text, a Slack message. The skill decides **defect** vs **feature** from the text (asks if it's unclear), explores the codebase, and drafts the ticket from the matching template:

- **Defect** — story, background with the suspected code path (`file:line`), Gherkin, steps to reproduce, expected vs actual, logs/errors.
- **Feature** — story, background and why, Gherkin, vertical slices (parent + child tickets if it's more than one slice), out of scope.

It never invents repro steps, error text, or scope. Anything unknown goes under *Unknowns*. It shows the draft, the team, and the project, then creates the ticket in **Triage** only after you confirm. Use the returned `PROJ-XXXX` ID for every step below.

**Ticket exists but is vague** → rewrite it in place:

```
/write-a-ticket PROJ-1234
```

Same exploration and template. Keeps every fact from the original description and comments. Confirms before writing to Linear.

### 2. Investigate

```
/investigate PROJ-1234
```

Enters plan mode, fetches the ticket, picks the sub-repo(s) and reads their `CLAUDE.md`, delegates code search to `Explore` agents, then presents a plan: root cause / gap with `file:line`, approach, files touched, open questions.

- Read-only — no edits, branches, or ticket changes.
- Root-cause claims are labeled **Confirmed** or **Hypothesis**.
- Cross-repo (FE + BE) → agree the API contract before implementing either side.

Review and approve the plan before moving on.

### 3. Implement

```
/implement PROJ-1234
```

Branches first: in each sub-repo touched it creates a worktree with `scripts/new-worktree.sh` on `feat/PROJ-1234-short-slug` (or `fix/`) off `origin/staging` and works there, since parallel sessions sharing the main checkout switch its branch mid-ticket. Already in a worktree on the ticket's branch → keeps it. The main checkout is used only if you ask. It then pins the branch with `artifacts.py record-branch`; `guard_git.py` blocks any later `git commit` from that session that lands on a different branch. `hotfix/` off `main` only on explicit request — see the Hotfix workflow in `CLAUDE.md`. The ticket ID stays in the branch name; later steps use it to find the ticket.

Then builds against the approved plan, recording non-obvious decisions as `docs/decisions/NNNN-<slug>.md`: tests at agreed seams, typecheck + affected tests while iterating, `/test-coverage` and the full suite once at the end.

Ends with `/code-review staging` — no separate review step. Parallel reviews of the diff since `staging` (Bugs and UI run only when relevant):

- **Standards** — follows the repo's documented conventions?
- **Spec** — does what the ticket asked, nothing missing, no scope creep?
- **Impact** — other callers/features sharing the touched code: **confined** or **cross-cutting**? Skipped when the touched code has no other users.
- **Bugs** — hunts logic bugs in the changed code (boundaries, error paths, async ordering, data shape) without seeing the ticket. Skipped when no executable logic changed.
- **UI** — design-system component choice, theme-awareness, loading/empty/error states, accessibility. Skipped when no client UI changed; lists what to eyeball in light and dark.

Fix real bugs and spec mismatches; skip style nits. Run `/code-review staging` by hand only if you edit code after `/implement` finishes (or wrote it without `/implement`). `/thermo-nuclear-code-quality-review` is available for a harsher maintainability pass.

### 4. Ship

```
/ship-it
```

Verify gate → commit (conventional message, no AI attribution) → push → PR (body written by `/pr`: Summary, Evidence, Merge Danger) → Linear QA handoff. If `/verify` hasn't run on the exact code being shipped, `/ship-it` runs it first; it stops if verify finds blockers. Say "skip verify" to override (flagged in the PR body).

`/verify` is tests + lint/typecheck + security review in parallel, one pass/blockers verdict (no code review; `/implement` covers it in step 3). No separate step: run it by hand only for an early signal before you're ready to ship. Its verdict is saved, so `/ship-it` won't re-run it on unchanged code (see *Workflow artifacts* below).

| Work type | PR base | Merge |
|---|---|---|
| Feature / fix (default) | `staging` | Squash and Merge |
| Hotfix (explicit only) | `main` | Merge Commit, then a `main` → `staging` PR (Merge Commit) |

Refuses to run on a base branch.

---

## Part 2 — Handing off for testing

The testing handoff lives **on the original Linear ticket** as a QA comment, so the story, acceptance criteria, PR, and test steps stay in one place.

### QA handoff comment

`/ship-it` runs this automatically after the PR opens. Run it by hand if the PR was opened another way:

```
/linear-qa-handoff
```

It resolves the ticket (branch name → PR title → PR body → asks you), pulls its acceptance criteria, and drafts:

```md
**PR:** <url>
**Branch:** `feat/PROJ-1234-...`

### What changed
2–4 plain-English sentences mapped to the ticket's problem.

### How to verify (QA)
- [ ] One checkbox per acceptance criterion — precondition, action, expected result
- [ ] Golden path + at least one edge case the diff touches

### Areas to regression-test
Specific screens/flows sharing code with the change.

### Data / env notes
Flags, env vars, roles, seed data QA needs.

### Known limitations / out of scope
What this PR intentionally doesn't cover + follow-up tickets.
```

- Shows the draft and asks before posting.
- One comment per PR — re-runs update it instead of duplicating.
- Never changes ticket status, assignee, or labels.
- Never invents acceptance criteria; asks if the ticket has none.

Use the **Areas to regression-test** list from `/code-review`'s Impact axis (step 3) — that's the blast radius QA should cover. The list isn't saved; take it from the review output in the same session.

### Deeper test plan (optional)

For risky or wide changes, generate a fuller manual checklist:

```
/qa-test-plan <PR-url-or-number>
```

Maps changed code to screens a tester can reach and builds **Action → Expected** tables on three axes:

- **Regression** — unchanged paths still behave like prod (including fallback / flag-off states).
- **New behavior** — the new path actually takes effect, not just "no error".
- **Side effects** — shared stores, re-renders, console, network calls.

Leads with the single highest-leverage test. Output only — the tester runs it. Paste it into the QA comment or the PR's test plan.

### New or changed endpoints

```
/linear-endpoint-handoff
```

Posts an API reference (path, params, example request/response, error codes) to the ticket for whoever consumes the endpoint. Separate from the QA comment.

### Follow-up tickets

Anything found out of scope during impact analysis, review, or testing becomes its own ticket:

```
/write-a-ticket "<description of the issue>"
```

Link it under *Known limitations / out of scope* in the QA comment.

---

## Workflow artifacts

Two kinds, per ticket. Local ones live in the sub-repo's `.git/agent/<TICKET-ID>/` (never tracked, shared across worktrees); the decisions log is tracked and ships in the PR.

| File | Written by | Read by | Tracked |
|---|---|---|---|
| `plan.md` | `/investigate` (after you approve the plan) | `/implement` in a fresh session | No, local |
| `decisions.md` (draft) | `/investigate` | `/implement`, which turns each entry into a tracked file | No, local |
| `verify.md` | `/verify` (verdict + working-tree fingerprint) | `/ship-it` gate | No, local |
| `docs/decisions/NNNN-<slug>.md` | `/implement` (from the draft, plus any made while building) | agents and people working in that area later | **Yes**, in the sub-repo PR |

One file per decision, numbered, the slug naming the topic so `ls docs/decisions/` reads as an index. Each is a title plus 1–3 sentences (context, decision, why), the ticket, and who decided (user or agent). Write one only when the decision is hard to reverse, surprising without context, and the result of a real trade-off — all three. When a later change reverses one, delete it or mark it `Status: superseded by NNNN-<slug>`; a dead one misleads every agent that reads it. <!-- lint-ignore -->

`python3 .claude/scripts/artifacts.py dir --repo <sub-repo>` prints the local folder for the current branch's ticket.

## Rules that apply throughout

- Never commit, push, or post to Linear unless told to in the current prompt (`/ship-it` counts as that authorization).
- No AI attribution in commits, PRs, or comments.
- Commits/pushes on base branches and AI attribution are blocked by the `PreToolUse` hook `.claude/hooks/guard_git.py` when Claude runs from this wrapper. Tests: `python3 -m unittest discover .claude/hooks`.
- Label root causes **Confirmed** vs **Hypothesis**.
- Git operations target the sub-repo, never this wrapper.
