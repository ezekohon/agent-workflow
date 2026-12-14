---
name: implement
description: "Implement a piece of work based on a spec or set of tickets."
disable-model-invocation: true
---

Implement the work described by the user in the spec or tickets.

If no spec is given, load the approved plan from `/investigate`: `cat "$(python3 "${CLAUDE_SKILL_DIR}/../../scripts/artifacts.py" dir --repo <sub-repo> --ticket <ID>)/plan.md"` (ticket ID from the argument, else the branch name, else ask; pass `--ticket` since the branch may not exist yet). If it doesn't exist, ask for a spec rather than guessing. The same folder may hold a `decisions.md` draft from `/investigate` (see Decisions below).

## Step 0 — Branch

Before editing anything, for each sub-repo the work touches, work in a worktree of its own — parallel sessions share the main checkout and switch its branch under you:

- Already in a worktree on this ticket's branch → keep it.
- Otherwise → `git -C <repo> fetch origin staging && bash "${CLAUDE_SKILL_DIR}/../../../scripts/new-worktree.sh" <repo> <type>/<TICKET-ID>-<slug> origin/staging` (`feat/` or `fix/`, e.g. `fix/PROJ-1234-legend-toggle`), then do every edit, test and git command in `worktrees/<repo>-<branch with / → ->`. Keep the ticket ID in the name; later steps resolve the ticket from it.
- Stacking on another ticket's unmerged branch → same, with that branch as the base instead of `origin/staging`.
- Hotfix (explicit request only) → `hotfix/<TICKET-ID>-<slug>` off `origin/main`.
- Main checkout instead of a worktree only when the user asks for it: `git -C <repo> checkout -b <branch> origin/staging`; on a base branch with a dirty tree, stop and ask.

Then record it, so `guard_git.py` blocks commits if the branch later changes: `python3 "${CLAUDE_SKILL_DIR}/../../scripts/artifacts.py" record-branch --repo <worktree> --ticket <ID>`.

Print the worktree path and branch per repo, then continue.

## Decisions

Record decisions in `docs/decisions/` of each touched sub-repo (create the folder if missing), one file per decision. They are tracked and ship in the PR, so agents working in this area later can read why. Start from the `decisions.md` draft in the artifact folder if there is one, and add more as you work. <!-- lint-ignore -->

Write one only when all three hold:

- **Hard to reverse**: undoing it later costs real work (data shape, API contract, a dependency, a user-facing behaviour people rely on).
- **Surprising without context**: someone reading the code would likely "fix" it back.
- **A real trade-off**: there were viable alternatives and one was rejected for a reason.

Easy to reverse, obvious, or no real alternative → skip it. Not a changelog.

File: `docs/decisions/NNNN-<topic-slug>.md`, next number after the highest in the folder, slug naming the topic (not the ticket) so `ls` reads as an index:

```md
# <Decision, stated as a title>

<1–3 sentences: the context, what was decided, and why.>

Ticket: <TICKET-ID> · Decided by: user | agent
```

Add `## Considered options` or `## Consequences` only when they say something the paragraph can't.

Before writing, `ls docs/decisions/` for one on the same topic. If this change reverses or replaces it, delete the old file, or add `Status: superseded by NNNN-<slug>` under its title if the history still matters. Never leave a dead one standing. If another PR took the same number first, renumber yours on rebase.

Use /tdd where possible, at pre-agreed seams.

Before reading any large existing file in full, `grep -n` for the symbol/section you need and `Read` with `offset`/`limit` around it — whole-file reads of anything past a couple hundred lines are the main token sink during implementation. Read in full only when you genuinely need the whole shape of a file (e.g. a small file, or one you're about to substantially rewrite).

Run typechecking and single affected test files regularly while iterating. Run /test-coverage and the full test suite once at the end — not after every fix-up round. If code-review turns up fixes, re-run only the tests for the files you touched, then the full suite once more before wrapping up. DON'T run browser tests unless explicitly told.

Once done, use /code-review to review the work. Its report is input for you, not the end of the task — don't hand it to the user and ask whether to act on it. Fix every 🔴/🟠 finding and every 🟡 one that's cheap and in scope, then re-run the affected tests (above). Push back only on findings that are wrong or out of scope, and say why in one line each. Re-review only if the fixes were substantial. Finish with a short list: fixed, rejected (with reason), and anything left that genuinely needs the user's call (a product decision, a spec ambiguity, scope change) — only those go to the user as a question.
