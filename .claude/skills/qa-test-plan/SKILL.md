---
name: qa-test-plan
description: Given a PR (or the current branch diff), produce a manual in-app QA test plan covering three axes — regression (does it break existing behavior), new behavior (do the changes work), and side effects (did anything unintended change). Use when the user asks "what should I test", "how do I test this PR in the app", "will this break anything", "QA plan", "test plan", or wants to verify a change manually before merge/deploy.
---

# QA Test Plan

Produce a **written, manual test checklist** for exercising a PR in the running app. Output only — the human runs the tests. Do not start servers or drive the app.

## Workflow

1. **Get the diff.**
   - PR URL/number given → `gh pr view <n> --repo <owner/repo> --json title,body,files,baseRefName` then `gh pr diff <n> --repo <owner/repo>`.
   - No PR given → diff the current branch vs its base (`git merge-base`), e.g. `git diff $(git merge-base HEAD origin/staging)...HEAD`.
   - Read the PR body — it states intent. Test against intent, not just code.

2. **Map changed code → user-facing surfaces.** For each changed file, trace who calls it to the actual screen/action a tester can reach (button, panel, URL, flow). A hook/util change usually fans out to several surfaces — list each consumer. This mapping is the core value; do not skip it.

3. **Identify the safety model.** Look for the change's failure mode:
   - Fallback/default behavior (e.g. `remote ?? CONSTANT`) → the absent/failed state should be **identical to today**. Make that the headline test.
   - Feature flag / conditional → test both branches (on and off).
   - Data migration / shape change → test old data and new data.

4. **Build the checklist along three axes** (below).

5. **Rank by leverage.** Lead with the single test that, if it passes, retires the most risk. Call it out explicitly.

## The three axes

Every plan must cover all three. Use a table per feature area: **Action → Expected**.

- **Regression — does it break what worked?** Exercise every surface the diff touches, in its *unchanged* path. If there's a fallback, run with the fallback active (block the endpoint / no flag / old data) and confirm behavior matches current prod exactly.
- **New behavior — do the changes do what the PR claims?** Drive the new path and assert the new value/state actually takes effect (not just "no error"). Prove it overrides the old behavior, don't just observe it not crashing.
- **Side effects — did anything unintended change?** Check neighbors of the changed code: shared state/stores, re-render or perf changes, console errors/warnings, network calls (count, payload, case conversion), and any partial/non-atomic update that could leave state half-applied.

## Simulating states without a backend

When the new path needs server state the tester can't easily produce, give a concrete way to fake it:
- **Block / 404 a request** — devtools Network → block request URL (tests the failure/fallback path).
- **Inject store state** — for Zustand: `useXStore.getState().setThing({...})` in the console, reload to reset.
- **URL params / localStorage** — for deep-link / persisted flows.
Only include techniques the stack supports; keep them to the lines needed.

## Output shape

```
## Test A — <headline / highest-leverage scenario>
<one line: how to get into this state>
| Area | Action | Expect |
|---|---|---|
...

## Test B — <new behavior with change active>
...

## Test C — <edge / partial / side-effect checks>
...

## Smoke
- console clean except <known expected warning>
- no render loops / network regression
```

End with one sentence naming the highest-leverage test and why passing it makes the change safe.

## Rules

- Concrete and reachable: every row is an action a tester can actually perform and an observable result. No "verify it works".
- Flag known gaps from the diff (unsupported partial cases, behaviors the PR explicitly doesn't cover) so the tester doesn't chase them.
- Don't pad. A 4-file PR doesn't need 30 rows — cover each touched surface once across the three axes.
