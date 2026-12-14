---
name: investigate
description: Research a Linear ticket OR a free-text description of a bug/feature (no ticket needed) against the codebase and produce a plan of action, without writing any code. Use when the user gives a Linear ticket ID/URL, or just describes an issue, and wants it investigated, scoped, or planned before implementation — "/investigate PROJ-1234", "/investigate the legend doesn't update after toggling a layer", "look into this ticket", "what's the plan for this bug".
---

# Investigate

Turn a Linear ticket, or a plain description of an issue, into a reviewed plan. Read-only on code: no edits, no commits, no ticket-status changes. The one write is the approved plan, saved outside the working tree (step 7).

## Workflow

1. **Enter Plan Mode** (`EnterPlanMode`) before touching the repo — this whole skill is research, not execution.

2. **Establish the problem statement.** Two input modes:
   - **Ticket** (ID or URL): use the Linear MCP `get_issue` to pull title, description, acceptance criteria, labels, team. If ambiguous or not found, ask the user.
   - **Description only** (no ticket): treat the user's text as the problem statement. Do not ask for or create a ticket. Restate it in 2-3 lines: observed behavior, expected behavior, where it happens (page/feature/env). Ask the user only if a missing detail blocks scoping (which feature? which env?); otherwise state your assumptions in the plan.

   In the rest of this skill, "ticket" means whichever of the two you have.

3. **Scope the sub-repo(s).** This wrapper repo holds the sub-repos (see the table in `CLAUDE.md`), each with its own `CLAUDE.md`. Decide which repo(s) the ticket touches from its content and team/label if present. For a description-only bug, infer from the symptom; if it could be FE or BE, investigate both. Read that sub-repo's `CLAUDE.md` first. If the ticket clearly spans repos, treat it as cross-cutting and investigate each relevant one.

4. **Delegate the codebase search.** Do not grep inline — spawn one `Explore` agent per sub-repo in scope (parallel if more than one). Brief it with the ticket's problem statement/acceptance criteria and instructions to locate relevant files, current behavior, and existing patterns that already solve part of this. For anything non-obvious (past incident, architectural constraint), check `.claude/memory/MEMORY.md` yourself first — pass anything relevant into the brief.

   **If the ticket already carries specific file:line grounding** (e.g. it was written by `write-a-ticket` or a prior investigation), do not have the agent re-verify every claim end-to-end. Spot-check only the 2-3 claims the plan will most depend on; skip re-fetching/re-pasting full code for claims that are just supporting color. Re-verifying ten already-cited file:lines in full is the single biggest token sink in this skill.

5. **Synthesize a plan** from the ticket + agent findings:
   - Root cause (bugs) or current gap (features) — cite file:line. Label each root-cause claim **Confirmed** (seen in logs, reproduced, real response/state checked) or **Hypothesis** (inferred from code), per root `CLAUDE.md`. For description-only bugs, where no ticket has already narrowed things, say what would confirm each hypothesis (log to check, repro steps).
   - Proposed approach, and which files/modules it touches.
   - Open questions or decisions that need the user's input before implementation.
   - Anything the codebase already provides that the naive approach would have reinvented.
   - Explicitly flag if this spans multiple sub-repos — the API contract must be agreed before either side is implemented (see root `CLAUDE.md`).

   **Write this yourself by default.** Only spawn a separate `Plan` agent when there's a genuine open design question the Explore findings didn't resolve (e.g. how to dedupe two competing approaches) — not to restate grounding you already have. When you do spawn one, point it at file paths (the ticket, `.claude/memory/MEMORY.md`, specific source files) rather than pasting their full contents into the prompt; it can `Read` them itself. Pasting the same ticket text and Explore output into a Plan-agent prompt, then having it hand back something you rewrite a third time into the plan file, is pure duplication — avoid the round-trip when you're confident enough to write the plan directly.

6. **Present via `ExitPlanMode`.** Pass the full plan as the `plan` argument. The plan is the deliverable — after saving it (step 7), stop. Do not implement anything and do not invoke `/implement` yourself; the user reviews the plan and decides separately when to run it.

7. **Save the approved plan** (ticket input only; skip for description-only). Once `ExitPlanMode` is approved, write the plan verbatim to `plan.md` for each sub-repo in scope, so `/implement` can resume from it in a fresh session:

   ```bash
   cat > "$(python3 "${CLAUDE_SKILL_DIR}/../../scripts/artifacts.py" dir --repo <sub-repo> --ticket <TICKET-ID>)/plan.md" <<'PLAN'
   <approved plan>
   PLAN
   ```

   It lives in the sub-repo's `.git/agent/<TICKET-ID>/`, so it is never tracked and is shared across worktrees. If the plan is rejected, write nothing.

   Also save the decisions made while planning to `decisions.md` in the same folder, so `/implement` can turn each into a tracked `docs/decisions/NNNN-<slug>.md`:

   ```bash
   cat > "$(python3 "${CLAUDE_SKILL_DIR}/../../scripts/artifacts.py" dir --repo <sub-repo> --ticket <TICKET-ID>)/decisions.md" <<'DECISIONS'
   ## <topic-slug>: <decision, as a title>
   <1–3 sentences: context, what was decided, why.> Decided by: user | agent
   Supersedes: <existing docs/decisions file, if any>
   DECISIONS
   ```

   Only decisions that are hard to reverse, surprising without context, and the result of a real trade-off — all three. While investigating, `ls docs/decisions/` in the sub-repo: an existing one on the topic is context for the plan, and if the plan reverses it, note it under `Supersedes`. Write nothing if there are none.

## Rules

- Never call `save_comment`, change ticket status/labels, or create branches/commits during investigation — this skill only reads.
- Description-only input: never create or modify a Linear ticket; if the user wants one afterward, point them to `/write-a-ticket`.
- If the ticket lacks acceptance criteria or is underspecified, say so in the plan rather than inventing scope.
- Keep the plan free of low-value padding — one paragraph of root cause beats five once the file:line is named.
- Default to writing directly (plan, synthesis) over delegating to another agent. Delegate only what's actually uncertain — file location, an unresolved design tradeoff — not steps you could already do yourself with what's in context.
