---
name: test-coverage
description: Checks whether a given function, component, or feature has test coverage, and if not, writes the missing unit and/or integration tests for it. Use when the user asks "does X have tests", "check test coverage", "add tests for X", "write tests for this fix/feature", or wants gaps in coverage filled after a bug fix.
---

# Test Coverage

## Quick start

Given a target (file path, function/component name, or feature description):

1. Locate the implementation and any existing tests for it.
2. If a Linear ticket (bug/user story) is linked or referenced — commit message, PR, branch name, or given directly — fetch it and pull out the repro steps / acceptance criteria. That's the actual path to cover, not just whatever code changed.
3. Classify what's covered: unit (pure logic in isolation) vs integration (component + store + network).
4. Covered already → say so, stop. Don't duplicate.
5. Missing → write unit tests for pure pieces, integration tests for the wiring between them.
6. Prove each new test can actually fail (break the logic, rerun, confirm red, revert).
7. Stage only the new test files — never unrelated dirty files.

## Workflow

### 1. Locate

Grep for the implementation and its existing test files (`*.test.ts(x)`, `*.integration.test.tsx`, or this project's equivalent naming). Read the implementation in full before judging coverage — don't infer from file names or line counts alone.

### 2. Check for a linked Linear ticket

Look for a ticket reference (commit message, PR title/description, branch name, or one the user gives you directly). If found, fetch it (Linear MCP `get_issue`) and read its repro steps or acceptance criteria — that's the ground truth for what "fixed"/"done" means, and it often names a specific user path (e.g. "single OPR export" vs. a similar-looking bulk/multi variant) that's easy to conflate with the wrong code path if you only look at the diff. Make sure the test you write actually exercises *that* path, not just the nearest function that changed. If multiple code paths implement the same fix (duplicated logic), cover the one the ticket describes first, then note the others as siblings worth the same coverage.

No ticket found → proceed from the diff/implementation alone, as before.

### 3. Classify what's covered

For each distinct behavior/branch, ask: is it exercised by an existing test? The seam most often missing isn't the pure helpers (those usually have unit tests) — it's the **wiring**: store → component → rendered output, real network calls mocked at the HTTP boundary, real user-facing behavior. That's where regressions actually slip through unit-only coverage (see this repo's PR #639: unit tests on the helpers passed, the integration between store and popup component was untested and broke).

### 4. Decide scope per gap

- Pure function/hook, no React, no network, no store → **unit test**.
- Component that reads a store, fetches data, or branches on state → **integration test**: real store, network mocked via MSW (or the project's equivalent), real render, assert on rendered output — not on internal function calls.
- Both missing → write both; the unit test locks down the pure logic, the integration test locks down that it's actually wired up.

### 5. Write tests

Reuse the project's existing harness and conventions instead of inventing new ones — a render helper, a store-reset utility, a mock-handlers directory are usually already there. For a worked example (Vitest + RTL + MSW) — harness reuse, handler conventions, mocking auth, module boundaries — see [REFERENCE.md](REFERENCE.md).

### 6. Prove the test is real

For at least one case per behavior: temporarily revert or break the implementation line the test targets, run the test, confirm it fails **for the right reason** (not a setup error), put the implementation back, rerun, confirm green. Do not skip this — a test that can't fail is false confidence, worse than no test.

### 7. Stage narrowly

`git status --short` first. Stage only the files you created or intentionally changed. Never `git add -A` / `git add .` when the working tree has unrelated dirty files (common in long-running branches). Do not commit unless the user explicitly asks — that's a standing rule in this codebase, not specific to this skill.

### 8. Report

- What was already covered (skip, don't touch).
- The linked ticket (if any) and the exact path it describes.
- What was missing and why it mattered.
- What you added — file paths, one line per behavior covered.
- Pass/fail proof from step 6.
- What's still out of scope (e.g. real backend contract, auth-gated flows, visual/CSS) and why — call the gap out, don't imply full coverage.

## When to stop and ask

- Target is ambiguous (multiple files/functions plausibly match) — ask which.
- No existing test harness or convention in this codebase for the kind of test needed — ask whether to bootstrap minimal scaffolding or skip.
- Making the test work requires stubbing something load-bearing (auth, permissions, a heavy sibling component) — fine to stub, but say so explicitly in the report; don't silently paper over it.
