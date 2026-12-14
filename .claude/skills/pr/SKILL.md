---
name: pr
description: Write a reviewer-friendly PR body for a sub-repo PR — a visual Summary, before/after Evidence, and Merge Danger (one-way vs two-way door, blast radius). Use when writing or rewriting a PR description, when the user says "write the PR body", "improve this PR description", or invokes /pr.
argument-hint: "[PR number/URL, or omit for current branch]"
---

Write the PR body for the given PR, or for the current branch's diff against its base (`staging` by default, `main` for `hotfix/*`). Read the diff, not the commit messages. Skip preambles; keep prose brief.

Use this template:

```markdown
## Summary

<diagram, diff-sketch, or tree>

## Evidence

- **Before:** <screenshot/output/failing test run>
  **After:** <screenshot/output/passing test run>

## Merge Danger

**Door:** <one-way or two-way>

<optional: description>

**Blast Radius:** <one-word description>

<optional: potential ramifications of merge>

> **Merge strategy:** Use **<Squash and Merge | Merge Commit>**.

Resolves <TICKET-URL>
```

## Summary

Pick the smallest view that makes the key point clear, using the visual menu in [show-me](../show-me/SKILL.md) (pseudocode, call tree, component tree, file tree, Mermaid, `diff` sketch, or a full block). Aim it at the diff, not a conversation. One or two visuals, each next to the line of text it supports. Use the project's domain terms.

## Evidence

Concrete before/after proof the change works.

- Screenshots are best when the change is visual.
- Otherwise execution evidence: the exact test that failed before and passes now (as pseudocode), or console/API output.
- Never invent evidence. If none was gathered, write `None gathered — <what would prove it>`.

## Merge Danger

- **Door:** two-way = cheap to revert. One-way = hard to undo: DB migrations, data backfills/deletes, writes to external systems (CRM, third-party APIs), public API contract changes, auth changes.
- **Blast Radius:** who/what can break if it's wrong — e.g. map rendering, legend, popups, SF sync, NL query, FE↔BE contract, mobile layout. Consider callers beyond the ticket's path.

## Footer

- Merge strategy per the Hotfix workflow in [CLAUDE.md](../../../CLAUDE.md): `staging` → **Squash and Merge**, hotfix to `main` → **Merge Commit**.
- `Resolves <Linear URL>` from the branch name (`proj-1234-...` → PROJ-1234). No ticket → omit the line, don't invent one.

## Output

- No PR yet: print the body for the user (or hand it to [ship-it](../ship-it/SKILL.md)).
- Existing PR: show the draft, and only run `gh pr edit <n> --body-file <file>` after the user confirms.
