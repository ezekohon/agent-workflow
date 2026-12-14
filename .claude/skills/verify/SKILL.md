---
name: verify
description: Final pre-push check on the current branch — runs tests, lint/typecheck, and a security review (in a subagent), then reports a single pass/blockers verdict. Use when the user says "verify", "check before pushing", "run the pre-push checks", "is this ready to push", or invokes /verify. Read-only on git — never commits, pushes, amends, or stashes.
argument-hint: [scope]
---

Final sweep before pushing. Run tests, lint/typecheck, and security review on the current branch's changes. No code review — `/implement` and the workflow already run `/code-review` before this. **Read-only on git** — never commit, push, amend, or stash.

## Inputs

- First argument (optional) — explicit scope: a sub-repo name, or `all`. If absent, auto-detect from changed files.

## Steps

### 1. Detect changed files
Run in parallel:
- `git status --short`
- `git diff --name-only HEAD`
- `git rev-parse --abbrev-ref HEAD` (current branch)
- If on a feature branch, also: `git diff --name-only <base>...HEAD`, where `<base>` = `git merge-base HEAD origin/staging` (sub-repos branch off `staging`; fall back to `main`/`master`/`develop` if there's no `staging`). Later steps reuse this `<base>`.

If there are no changes vs HEAD and no commits ahead of base, tell the user "no changes to verify" and stop.

### 2. Determine scope
If a scope argument is provided, use it. Otherwise infer from changed paths.

Detect the runner per sub-repo (run from that sub-repo's directory), preferring commands documented in its `CLAUDE.md`:
- `package.json` exists → run the `test` script if present (`jq -r '.scripts.test' package.json`); skip if `test` is missing.
- `pyproject.toml` or `pytest.ini` → `pytest`.
- `Cargo.toml` → `cargo test`.
- `go.mod` → `go test ./...`.
- If nothing matches, report "(no test runner detected)" and continue with security review only.

Always read the actual `package.json` scripts at runtime — don't assume `npm test` does what you expect.

**Prettier: changed files only** (JS/TS sub-repos with prettier). Don't run a whole-tree `format:check` — it fails on files already unformatted on the base. With `<base>` = the merge-base from step 1:

```bash
{ git diff --name-only --relative --diff-filter=d <base> -- src; git ls-files --others --exclude-standard -- src; } \
  | sort -u | grep -E '\.(js|jsx|ts|tsx|json|css|md)$' | xargs -r npx prettier --check
```

For each file it flags, check the base version: `git show <base>:./<file> | npx prettier --check --stdin-filepath <file>`. Unformatted on base too → list it as pre-existing (⚠, not a blocker). Formatted on base → the branch broke it → ✗ blocker.

### 3. Run checks
Tests compete for CPU with everything else, and vitest's 5s default timeout then fails unrelated tests. So:
- **Wave A (one message, in parallel):** every affected sub-repo's lint/typecheck command, plus the security review subagent below.
- **Wave B (after wave A finishes):** the test commands, one sub-repo at a time, nothing else running.

Use `cd <sub-repo> && <command>` so each runs in the right directory.

**Security review runs in an `Agent` subagent** (`subagent_type: general-purpose`), not the `security-review` skill via the Skill tool — that skill ends its reply on the report, which would end this turn before steps 5–6. Prompt it to review `git diff <base>...HEAD` plus uncommitted changes in each affected sub-repo for security issues (injection, authn/authz gaps, secrets, unsafe deserialization, SSRF/XSS, sensitive data in logs), and return each finding as severity + `file:line` + one line, or "no findings". Its result is input to step 5; keep going.

**Flaky-test retry.** If a test file fails, re-run that file once on its own (the runner's single-file form, e.g. `npx vitest run <file>` or `pytest <file>`). Passes alone → list it as ⚠ flaky under load, not a blocker. Fails again → ✗ blocker.

### 4. Capture output
For each command:
- Capture stdout + stderr + exit code.
- On failure, surface the **first 30 lines** of relevant output (filter for FAIL/ERROR markers when possible), then "(N more lines)".
- On success, just note ✓ with timing if available.

### 5. Aggregate report
Output a single block:

```
## Verify report — branch <name>

### Tests
- ✓ backend (pytest)              — 142 passed in 8.3s
- ✗ client (vitest)               — 2 failed
    > FAIL  src/foo.test.tsx
    > <first 30 lines>
- — server                         — (no changes)

### Lint / Types
- ✓ prettier (changed files)
- ✓ lint
- ✓ type-check
- ✗ server type-check               — 3 errors
    > <first 30 lines>

### Security review
- ✓ no findings
  (or)
- ✗ 2 findings: <severity counts>
    - <one-line each>

### Verdict
✅ READY TO PUSH
  (or)
❌ BLOCKERS:
  - <actionable item 1>
  - <actionable item 2>
```

### 6. Record the verdict
Don't end the turn on the report — record it first. For each sub-repo with changes, save the report so `/ship-it` can gate on it:

```bash
python3 "${CLAUDE_SKILL_DIR}/../../scripts/artifacts.py" record-verify --repo <sub-repo> --verdict <PASS|BLOCKERS> <<'REPORT'
<the report from step 5>
REPORT
```

`PASS` only for `READY TO PUSH`. The script stamps a fingerprint of the working tree, so any later edit invalidates it. Skip for repos outside this workspace's sub-repos.

### 7. Hard rules
- **No git mutations.** No `commit`, `push`, `amend`, `stash`, `checkout`, `reset`, `restore`, `clean`. (`record-verify` only writes under `.git/agent/` and uses a temporary index; it never touches the real index or working tree.)
- If a sub-repo has no tests, report `(no tests)` — do not fail the run.
- If `npm test` would launch in watch mode, force a single-run flag (`-- --run` for vitest, `--watchAll=false` for jest).
- Verdict is `READY TO PUSH` only when **everything** is ✓, ⚠ (pre-existing format / flaky-under-load), or `(skipped)`. Any ✗ → `BLOCKERS`.
- When `/ship-it` invoked this skill, return to ship-it after step 6 (re-run its gate); this report is not the end of the turn.
