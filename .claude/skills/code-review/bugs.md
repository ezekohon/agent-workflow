# Bug-hunt checks

**Bugs** axis of `code-review`. Question: does the code this diff wrote or changed misbehave, whatever the ticket asked for? Deliberately not given the spec — a bug hunt anchored to the ticket only finds what the ticket anticipated.

## Gate

Skip the agent and report `Bugs: skipped (no executable logic changed)` when every changed file is one of: docs/markdown, skills, tests only, lockfiles, generated files (`openapi.json`, snapshots), static assets, or pure style/markup with no new conditions, handlers, or data flow. Otherwise run the agent.

## Agent

One `general-purpose` agent for the whole diff (it needs `Read`/`Grep`). Give it the diff file, the commit list, and the sub-repo `CLAUDE.md` paths — **not** the ticket or spec. Brief it to trace each changed function end to end (inputs → branches → side effects → callers' use of the result) and look for:

1. **Boundary values** — null/undefined/empty list, zero, one item, off-by-one, `0`/`""` treated as missing, NaN, huge inputs.
2. **Error paths** — swallowed or unhandled rejections, `try` that hides the failure, partial writes with no rollback, a failure branch that leaves state half-applied.
3. **Async and ordering** — missing `await`, races between concurrent calls, stale closures, effect dependency arrays, state read after an `await` that may have changed, unmounted-component updates.
4. **Data and types** — wrong key/column/units, camel↔snake mismatch across the FE↔BE boundary, lng/lat order, SRID, a cast or `as` that hides a real shape mismatch, optional field read as required.
5. **Resource and perf traps** — unbounded loops or queries, N+1, listener/timer/subscription never cleaned up, work on every render.
6. **Logic slips** — inverted condition, `&&`/`||` precedence, wrong variable, copy-paste leftover, unreachable branch, a condition that is always true or false.

Only code this diff wrote or changed. Pre-existing bugs seen on the way: at most a few lines under a final `Pre-existing (not blocking)`, never as findings. Skip anything lint, the type-checker, or Prettier already enforces.

Every finding needs `path:line`, the concrete trigger (input or sequence that makes it fail) and what goes wrong. No trigger = not a finding. Read-only: no edits, no tests, no commits.

## Output

- One line per finding: `<severity> path:line — trigger → failure. fix.` using the code-review scale. A reproducible wrong result, crash, or data loss is 🔴/🟠.
- Label each **Confirmed** (read the failing path and the guard that would stop it, and there is none) or **Hypothesis** (depends on runtime state or inputs not checked). Never state a hypothesis as settled.
- If nothing found, say `Bugs: no findings` plus the two or three riskiest paths examined, so "no findings" is checkable.
- Under 400 words.
