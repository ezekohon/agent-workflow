---
name: write-a-ticket
description: Write a well-specified Linear ticket from scratch, or rewrite an existing one so it has a proper user story, Gherkin acceptance criteria, and codebase-grounded context. Use when the user passes a ticket ID/URL to improve ("/write-a-ticket PROJ-1234", "rewrite this ticket", "this ticket is too vague, spec it out") or a raw idea/bug report to turn into a ticket ("/write-a-ticket users can't export the layer list").
---

# Write a Ticket

Produce a ticket a developer can pick up cold and implement without asking questions. Two modes, decided from the skill argument:

- **Rewrite** — argument contains a Linear ticket ID (`[A-Z]{2,}-\d+`) or URL. Fetch it, improve it in place.
- **Create** — argument is free-form text (idea, bug report, Slack paste). Draft a new ticket.

If the argument is empty, ask what the ticket is about. Do not guess.

Ticket type: **defect** if the argument describes something broken/regressed/unexpected, otherwise **feature**. If the existing Linear ticket has a Bug label or the text says "broken / not working / regression / crash", it is a defect. Ambiguous → ask.

## Workflow

1. **Fetch (rewrite mode only).** `mcp__855d38d6-6d88-4348-9bee-c1d56b4b45dd__get_issue` for title, description, labels, team, project, state. Also `list_comments` — the real spec is often buried in a comment thread. Never discard information from the original: everything factual in the old description or comments must survive into the rewrite (moved into the right section, reworded is fine).

2. **Scope the sub-repo(s).** This wrapper holds the sub-repos listed in `CLAUDE.md`. Decide from the ticket content which are in scope. Read that sub-repo's `CLAUDE.md`. Read `.claude/memory/MEMORY.md` in this wrapper for prior decisions on the same area.

3. **Explore the codebase.** Delegate — do not grep inline. Spawn one `Explore` agent per sub-repo in scope (parallel), briefed with the ticket text verbatim plus:
   - **Defect:** find the code path that produces the reported behavior; report file:line of the likely fault, what the current code actually does, and which other callers share it.
   - **Feature:** find where this would live, existing patterns/utilities/components that already do most of it, the domain vocabulary used in that area (type names, field names, route names), and any ADR or `docs/` note constraining the area.
   - Both: report anything that makes this bigger than it looks (migrations, third-party API limits, auth/permission gates, external-system fields).

   Skip exploration only for pure copy/config tickets with no code surface.

4. **Use the project's vocabulary.** Title and description must use the names the codebase and team actually use (entity, field and route names) — not invented synonyms. Respect ADRs and documented constraints found in step 3; if the obvious approach violates one, say so in *Background and Why* instead of silently proposing it.

5. **Prefactoring pass (feature mode).** "Make the change easy, then make the easy change." If exploration shows the current shape fights the feature, call out the prefactor explicitly and make it the first slice. Only when the exploration found real friction — do not invent refactors.

6. **Draft vertical slices (feature mode).** Break the work into tracer bullets:
   - Each slice cuts a narrow but COMPLETE path through every layer it touches (schema → API → UI → tests). Vertical, never "do all the backend" then "do all the frontend".
   - Each slice is demoable or verifiable on its own.
   - Each slice fits one fresh context window.
   - Prefactoring slices come first.

   One slice → write one ticket. Multiple slices → write a parent ticket (story + why + the slice list) and one child ticket per slice, each with its own full Gherkin. State the slice count to the user before writing them all.

7. **Write the description** using the exact template below for the type.

8. **Resolve project and status** before presenting the draft:
   - **Project** — `list_projects` scoped to the team. Pick the project from the ticket's subject matter, from the parent/related ticket's project, or from the project the user named. If more than one plausibly fits, list the candidates and ask — do not guess. In rewrite mode, keep the project already on the ticket unless it's empty or clearly wrong.
   - **Status** — `list_issue_statuses` for the team, find the Triage state by name. New tickets always land in Triage. Rewritten tickets move to Triage only if they haven't started (Backlog / Todo / unstarted); a ticket already In Progress or beyond keeps its state — say so instead of dragging live work backwards. If the team has no Triage state, use its first backlog/unstarted state and tell the user which one.

9. **Confirm.** Present the full draft plus the resolved `project` and `state`, then ask:
   - rewrite → **`apply to <TICKET-ID> (project: <P>, status: <S>)? (y / edit / skip)`**
   - create → **`create in <TEAM> (project: <P>, status: Triage)? (y / edit / skip)`**

10. **Submit to Linear** on confirm — `save_issue`:
   - Rewrite: existing `id` + `title`, `description`, `project`, `state`. Nothing else — no assignee, labels, estimate, priority, cycle changes.
   - Create: `team`, `title`, `description`, `project`, `state: "Triage"`. Ask for team if it can't be inferred from the argument or the conversation. Children get `parentId` of the parent ticket, and the same project + Triage state.
   - Slices: submit the parent first, then each child with the returned parent id.
   - Report the ticket URL(s) back, with project and status.

## Feature template

```md
## Story

As a [user type],
I want to [action],
so that I can [value/goal].

## Background and Why

Why this matters now, and what the current state is — grounded in the codebase
(name files/modules, `file.ts:42` where it helps). Include constraints found
during exploration: existing patterns to reuse, ADRs that apply, migrations or
permissions involved.

## Gherkin

1. Feature: [High-level feature name]
   1. Scenario: [What the user is trying to do]
      1. GIVEN [initial context or system state]
         WHEN [user action or system event]
         THEN [expected outcome]
   2. Scenario: [Edge case or alternate path]
      1. GIVEN [initial context or system state]
         WHEN [user action or system event]
         THEN [expected outcome]

## Slices

Only when the work is more than one slice. Ordered, prefactor first, each one
demoable:

1. [Slice name] — narrow path through [layers], verifiable by [how]
2. ...

## Out of scope

What this ticket deliberately does not cover.

## Unknowns

Anything still undecided or needing investigation. Empty section → delete it.
```

## Defect template

```md
## 🐞 Story

As a [user type],
I want to [action],
so that I can [value/goal].

## Background and Why

What is broken or unexpected. Where it occurs (feature, screen, flow, endpoint).
How it was discovered (QA, user report, automated test, prod alert). Include the
suspected code path from exploration — `file.ts:42` — and note whether other
callers share the same fault.

## Gherkin

1. Feature: [High-level feature name]
   1. Scenario: [What the user is trying to do]
      1. GIVEN [initial context or system state]
         WHEN [user action or system event]
         THEN [expected outcome]
   2. Scenario: [Related case that must also hold]
      1. GIVEN [initial context or system state]
         WHEN [user action or system event]
         THEN [expected outcome]

## Steps to Reproduce

1. Go to [...]
2. Click on [...]
3. Observe [...]

## Expected Behavior

What should happen instead.

## Actual Behavior

What currently happens.

## Unknowns

Anything unclear or needing further investigation.

## Logs / Errors / Crashes

Error text, stack traces, failing request/response. Verbatim, in a code block.

## Linked Tickets

- Original story (if applicable)
- Related bugs or affected areas
```

## Rules

- Gherkin scenarios are the acceptance criteria — they must be concrete and testable. No "THEN it works correctly". If you can't name the observable outcome, it's an Unknown, not a scenario.
- Never invent reproduction steps, error text, log output, or user reports. Unknown → put it under *Unknowns* and ask the user.
- Never invent scope. A vague ticket becomes a ticket with an honest *Unknowns* section, not a ticket with imagined requirements.
- Read-only on everything except the ticket's title, description, project, and status. No branches, no commits, no code edits, no label/assignee/estimate/priority changes.
- Every ticket this skill writes ends up in **Triage** with a project assigned — that's the handoff state for someone to prioritize. A ticket with no project is not finished; resolve it or ask.
- Always confirm before writing to Linear (never commit, push, or post unless told to in the current prompt). Applies to `save_issue` too.
- Cross-repo ticket → say so in *Background and Why* and require the API contract be agreed first (root `CLAUDE.md`). Prefer splitting into a BE slice and an FE slice with the contract stated in both.
- Delete empty template sections rather than shipping `[TBD]` placeholders.

## Failure modes

- **Linear MCP unavailable** → print the full draft in chat for manual paste; do not retry blindly.
- **Ticket ID not found** → say the ID 404'd, ask whether to create instead.
- **Argument is both** (ticket ID + extra instructions, e.g. `PROJ-1234 also cover the mobile case`) → rewrite mode, treat the extra text as additional input to fold in.
