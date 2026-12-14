---
name: linear-qa-handoff
description: Post a QA-oriented comment to a Linear ticket summarizing what a just-created PR did to solve the issue. Use after creating a PR (via `gh pr create`, `create_pull_request`, or the `ship-it` skill) when the work resolves a Linear ticket, or when the user says "comment on Linear", "QA handoff", "notify Linear", "post PR summary to ticket". Auto-trigger immediately after a successful PR creation in this repo.
---

# Linear QA Handoff

Post a QA-oriented comment to the Linear ticket linked to a freshly created PR. Audience is the QA engineer who will verify the fix — not other devs.

## When to run

- Right after `gh pr create` / `mcp__github__create_pull_request` succeeds.
- When user invokes `/linear-qa-handoff` or asks to "post to Linear / QA comment / notify ticket".
- Skip silently if no Linear ticket can be resolved AND user did not explicitly ask.

## Inputs needed

1. **PR URL or number** — usually fresh from the PR creation step.
2. **Linear ticket ID** (e.g. `ENG-123`) — resolve via fallback chain below.
3. **Diff context** — what changed and why (already in conversation from the PR step).

## Ticket resolution (fallback chain)

Try in order, stop at first hit:

1. **Branch name** — extract `[A-Z]{2,}-\d+` from current branch (`git rev-parse --abbrev-ref HEAD`). Common patterns: `feat/ENG-123-foo`, `ENG-123/bar`, `fix-ENG-123`.
2. **PR title** — same regex against PR title.
3. **PR body** — same regex against PR description (look for `Closes ENG-123`, `Fixes ENG-123`, bare mentions).
4. **Ask user** — "No Linear ticket found in branch/PR. Which ticket? (e.g. ENG-123)". Accept "skip" to abort.

Verify the resolved ID exists with `mcp__github... get_issue` — wait, use the Linear MCP: `mcp__855d38d6-6d88-4348-9bee-c1d56b4b45dd__get_issue` with `id: "ENG-123"`. If it 404s, fall through to next step in the chain.

## Comment shape (QA-focused)

Pull the ticket title + description via `get_issue` so the comment can map changes back to the original problem / acceptance criteria. Then write Markdown body with these sections — omit any section that has nothing real to say, do not pad:

```md
**PR:** <full PR URL>
**Branch:** `<branch-name>`
**Author:** @<author>

### What changed
Plain-English summary of the fix or feature, mapped to the ticket's problem statement. 2–4 sentences. No file lists, no diff dumps.

### How to verify (QA)
- [ ] Concrete reproduction step the QA can follow — preconditions, action, expected result.
- [ ] One checkbox per acceptance criterion from the ticket. If the ticket has none, derive from the PR.
- [ ] Cover the golden path AND at least one edge case the diff actually touches.

### Areas to regression-test
Modules / pages / endpoints / flows that share code with the change and could regress. Be specific (e.g. "Order detail page → Items panel", not "frontend").

### Data / env notes
Migrations, feature flags, env vars, seed data, or auth roles QA must have set. Skip section if none.

### Known limitations / out of scope
Anything in the ticket that this PR intentionally does NOT address, plus follow-up tickets if any.
```

## Workflow

1. Confirm PR exists — capture URL, number, title, body, branch, author.
2. Resolve ticket ID via fallback chain.
3. `get_issue` on the ticket to pull title, description, acceptance criteria, status.
4. Draft the comment body from the PR diff already in context + ticket fields. Do NOT re-read every changed file unless context is missing — use what was just produced for the PR description.
5. Show the drafted comment to the user and ask "post to <TICKET-ID>? (y / edit / skip)". Skip step on auto-trigger only if user has previously opted into silent posting in this session.
6. On confirm: `mcp__855d38d6-6d88-4348-9bee-c1d56b4b45dd__save_comment` with `issueId: "<TICKET-ID>"` and `body: <markdown>`. This creates a top-level thread on the issue.
7. Report back: ticket URL + one-line confirmation.

## Rules

- One comment per PR per ticket — if a comment from this skill already exists on the ticket (scan via `list_comments` for the PR URL string), update it instead of posting a duplicate. Pass the existing comment `id` to `save_comment`.
- Never change ticket status, assignee, or labels. Comment only.
- Never invent acceptance criteria. If the ticket has none and the PR is unclear, ask the user before posting.
- Do not @-mention anyone unless the user explicitly named them.
- If multiple ticket IDs match (e.g. PR closes 3 tickets), post the same comment to each and confirm the list with the user first.
- Never commit, push, or post unless told to in the current prompt — this skill posts to Linear, which is a side effect on a shared system; always confirm before posting unless the user pre-authorized in the current prompt.

## Failure modes

- **Linear MCP not connected** → tell user "Linear MCP unavailable, cannot post. Comment draft below — paste manually:" then print the body.
- **Ticket ID ambiguous** → list candidates, ask user to pick.
- **`save_comment` errors** → quote the exact error, do not retry blindly.
