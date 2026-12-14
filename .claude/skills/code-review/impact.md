# Impact checks

Shared by the **Impact** axis of `code-review` and by the standalone `impact-analysis` skill. Question: is the change confined to what it was written to fix, or can it affect other features, flows, or callers?

## Gate

Before spawning an agent, grep each changed function, component, store, hook, or endpoint for other callers/readers. Skip the agent and report `Impact: confined — skipped (no other users of <symbols>)` when **all** hold:

- no changed symbol has callers/readers outside the diff
- the change doesn't alter *when* or *how often* something fires (early return, stale→fresh read, timing/race, event order)
- no shared state shape (store, DB column, API response, event payload) changed

Otherwise run the checks.

## Agent

One `Explore` agent per touched sub-repo. Give it the diff file/command, the changed `file:line`s, the sub-repo `CLAUDE.md`, and relevant memory context (`.claude/memory/MEMORY.md`) — don't make it rediscover what you already know. Brief it on all five checks:

1. **Shared consumers** — every other feature/flow that reads/writes the same state, calls the same function, or renders the same component. Cite the write path and every read path with `file:line`.
2. **Behavior-changing edge cases** — could the change produce a *different* outcome than before in a race, async-timing, or ordering edge case, and does any other flow depend on the old timing/ordering?
3. **Was the old behavior intentional?** — check comments and `git log -p` / `git blame` on the touched lines and any code mirroring the old pattern, for a reason it was deliberate rather than a bug.
4. **Same pattern elsewhere** — other callers of the changed function and other places with the same shape of code (same anti-pattern, or same fix already applied): one-off or recurring class?
5. **Downstream idempotency/safety** — if a side effect now fires more, less, or in a different order, is it safe to run twice / skip once / reorder? Look for `try/catch`, existence guards, "already deleted, ignore"-style comments.

Every claim needs `file:line`; "seems fine" without a citation isn't a finding. Read-only: no edits, no tests, no commits.

## Output

Synthesize — don't relay the agent's dump:

- First line: **Confined** or **Cross-cutting**, plainly.
- Findings as `<severity> path:line — risk. fix.` using the code-review severity scale. A real risk to another feature is 🟠 or 🔴; never soften it to make the change look safer.
- One line confirming (or contradicting) that no code relies on the old behavior on purpose.
- **Areas to regression-test** — short list of user-visible features/flows outside the change's intent that share the touched code. QA handoff uses it.
- Under 400 words.
