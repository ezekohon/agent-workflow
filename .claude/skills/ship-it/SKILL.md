---
name: ship-it
description: "Ship the current branch end-to-end — commit staged/unstaged changes with a generated conventional-commit message, push the feature branch, open a PR with the correct base branch and merge strategy, then post a Linear QA handoff. Use when the user says \"ship it\", \"ship this\", \"commit push pr and linear\", \"commit and open a PR then notify Linear\", or asks to run the full release flow in one shot. Refuses to push to a base branch (main/master/staging/develop)."
---

# Ship It

Chains the repetitive release flow into one command:

**commit → push → PR → Linear QA handoff**

Assumes you are already on a feature branch with the changes you want to ship.
This skill does NOT create the branch — if you are on a base branch, it stops
and tells you to create a feature branch first.

## Workflow

### Step 1 — State assessment (one bash call)

```bash
git branch --show-current && echo "---" && git status --short && echo "---" && git diff --stat HEAD
```

**Stop conditions:**
- Current branch is `main`, `master`, `staging`, or `develop` → **refuse**. Tell
  the user to create a feature branch first. Do nothing else.
- Working tree clean **and** the branch already matches its remote → nothing to
  ship; report and stop.

### Step 1b — Verify gate

```bash
python3 "${CLAUDE_SKILL_DIR}/../../scripts/artifacts.py" gate --repo <repo-being-shipped>
```

- **Exit 0** → `/verify` already passed for this exact code; continue.
- **Exit 1** (no result, or code changed since the last run) → run the
  [verify](../verify/SKILL.md) skill now, then re-run the gate. Continue only
  if it now exits 0.
- **Exit 2** (or still non-zero after running `/verify`) → **stop**. Relay the
  blockers from the verify report; the user fixes them, then runs `/ship-it`
  again.

The check compares the working tree's content, so it still holds after Step 2
commits it.

**Once the gate exits 0, run Steps 2–4 straight through — commit, push, and
open the PR without pausing to ask or to show the verify report first.**
Invoking `/ship-it` is the authorization. Don't end the turn after `/verify`
passes; it is a gate, not a stopping point. A nested skill (`/verify`, or
anything it calls) ending its reply does not end ship-it — continue to Step 2.

Skip the gate only when the user explicitly says so in the current prompt
(e.g. "ship it, skip verify"), and add `> ⚠️ Shipped without a passing /verify.`
to the PR body.

### Step 2 — Commit

- Write a conventional-commit message from the diff (`git diff HEAD` only if
  >5 files or unrelated concerns). Subject: `type: description` or
  `[TICKET] type: description` — `feat:`/`fix:`/`chore:`/`refactor:`, imperative,
  ≤72 chars, no trailing period. Body explains what + why.
- Stage and commit (skip if working tree already clean):

```bash
git add -A && git commit -F - <<'EOF'
<subject>

<body wrapped at 72 chars>
EOF
```

> **Attribution:** Do NOT add `Co-Authored-By`, `Generated with`, or any AI
> attribution trailer. Commits are authored solely by the user (org rule).

### Step 3 — Push

```bash
git push -u origin "$(git branch --show-current)"
```

### Step 4 — Open PR (base + merge strategy)

**The PR base is always `staging` by default.** Open the PR against `staging`
with **Squash and Merge** unless the user explicitly opts into the hotfix path
(per the Hotfix workflow in [CLAUDE.md](../../../CLAUDE.md)).

| Work type | PR base | Merge strategy note in PR body |
|---|---|---|
| Feature or fix (**default**) | `staging` | **Squash and Merge** |
| Hotfix (only on explicit request) | `main` | **Merge Commit** — preserve history; then back-merge via a `main` → `staging` PR (Merge Commit) |

Use the hotfix path (base `main`) **only** when the user explicitly says
"hotfix", "urgent", "straight to prod", or the branch is `hotfix/*`. In every
other case the PR targets `staging`.

Write the PR body with the [pr](../pr/SKILL.md) skill (Summary, Evidence,
Merge Danger, merge-strategy + `Resolves` footer). Use the Step 1b `/verify`
results as Evidence. Save it to a temp file, then:

```bash
gh pr create --base staging --title "<commit-subject>" --body-file <body-file>
```

Capture the PR URL from the output.

### Step 5 — Linear QA handoff

Invoke the [linear-qa-handoff](../linear-qa-handoff/SKILL.md) skill with the PR
URL. It resolves the ticket from the branch/PR, drafts the QA comment, and posts
it. Follow that skill's rules (one comment per PR, confirm before posting unless
the user already authorized the full flow in this prompt).

### Step 6 — Report

Branch, commit hash, PR URL, Linear ticket — one line each. Note the merge
strategy the reviewer should use.

## Rules

- **Never push to `main`, `master`, `staging`, or `develop`.**
- If no Linear ticket resolves, finish steps 1–4 and tell the user Linear was
  skipped — do not invent a ticket.
- Reuse the existing skills above; do not re-derive their logic here.
