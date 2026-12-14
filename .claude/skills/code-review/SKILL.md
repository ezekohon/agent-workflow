---
name: code-review
description: Review a diff along up to five axes — Standards (does the code follow this repo's documented coding standards?), Spec (does the code match what the originating Linear ticket/PRD asked for?), and Impact (can it break other features/callers beyond its intent? skipped when the touched code is unshared), plus two gated axes: Bugs (logic hunt without the spec; skipped when no executable logic changed) and UI (design-system conformance; skipped when no client UI changed). Runs the reviews in parallel sub-agents and reports them side by side with severity tags. Takes either a fixed point (commit, branch, tag, merge-base) for local changes, or a GitHub PR URL/number — in PR mode it then posts the findings the user picks as a GitHub review (as a comment, no approve/request-changes verdict). Use when the user wants to review a branch, a PR, work-in-progress changes, asks to "review since X", "review this PR", "draft a review on PR #N", or "leave comments on <pr-url>".
argument-hint: <fixed-point | pr-url | pr-number owner/repo>
---

Multi-axis review of a diff:

- **Standards** — does the code conform to this repo's documented coding standards?
- **Spec** — does the code faithfully implement the originating ticket / PRD / spec?
- **Impact** — is the change confined to its intent, or can it affect other features, flows, or callers?
- **Bugs** — does the changed code misbehave on its own, judged without the spec? Gated.
- **UI** — does new client UI follow the design system and hold up in both themes and every state? Gated.

All axes run as **parallel sub-agents** so they don't pollute each other's context, then this skill aggregates their findings.

## Severity

Every finding carries one tag. Callers (`verify`, PR mode) rely on it.

- 🔴 Blocker — should not merge (bug, data loss, security)
- 🟠 Major — fix before merge, but not breaking
- 🟡 Minor — worth doing, doesn't block
- ⚪ Nit — preference/question, ignorable

Never downgrade a suspected Blocker/Major to a question without verifying it first (read the surrounding code).

## Process

### 1. Pin the diff

**Local mode** — argument is a commit SHA, branch, tag, `staging`, `HEAD~5`, etc. If none given, ask.

- Diff: `git diff <fixed-point>...HEAD` (three-dot, against the merge-base). Commits: `git log <fixed-point>..HEAD --oneline`.
- Confirm the ref resolves (`git rev-parse <fixed-point>`).

**PR mode** — argument matches `https?://github\.com/([^/]+)/([^/]+)/pull/(\d+)`, or is a bare number plus `owner/repo` (bare number without repo → stop: "I need the repo. Pass `<num> owner/repo` or the full URL.").

- Verify `gh auth status`.
- In parallel: `gh pr view <N> --repo <OWNER>/<REPO> --json title,body,author,baseRefName,headRefName,files,additions,deletions,isDraft,mergeable,mergeStateStatus,headRefOid` and `gh pr diff <N> --repo <OWNER>/<REPO>`. Save the diff to a file in the scratchpad so sub-agents can read it.
- Keep `headRefOid` (needed to post). If draft, flag it and ask whether to proceed. If `mergeable` is `CONFLICTING`, note it for the summary.

**Both modes** — fail here, not inside each sub-agent:

- Empty diff → say so and stop.
- Diff > 2000 lines → warn and ask whether to proceed or focus on specific files.
- Save the diff to a scratchpad file in local mode too, so every sub-agent reads the same file.

### 2. Identify the spec source

In order:

1. A Linear ticket ID (`PROJ-1234`) in the branch name, commit messages, or PR title/body — fetch via the Linear MCP (`get_issue`).
2. A path the user passed as an argument.
3. A PRD/spec file under `docs/`, `specs/`, or `.scratch/` matching the branch name or feature.
4. Nothing found → ask the user. If there isn't one, skip the **Spec** sub-agent and report "no spec available".

### 3. Identify the standards sources

The target sub-repo's `CLAUDE.md`, plus anything documenting how code should be written (`CODING_STANDARDS.md`, `CONTRIBUTING.md`, etc.). Include the wrapper `CLAUDE.md` rules (e.g. minimal comments).

### 4. Gate the optional axes

Apply each gate here (a quick grep or file-list check, not in a sub-agent). A skipped axis gets its one-line result and no agent.

- **Impact** — [impact.md](impact.md) **Gate**. Skip → `Impact: confined — skipped`.
- **Bugs** — [bugs.md](bugs.md) **Gate**. Skip → `Bugs: skipped (no executable logic changed)`.
- **UI** — [ui.md](ui.md) **Gate**. Skip → `UI: skipped (no client UI changed)`.

### 5. Spawn the sub-agents in parallel

Send a single message with all `Agent` tool calls. Use `general-purpose` for Standards, Spec and Bugs; Impact uses `Explore`, one per touched sub-repo; UI uses a single `Explore`.

Point each agent at **paths**, not pasted text: the diff command (or saved diff file), the spec file path, the standards file paths. Let the agent `Read` them itself. Do not inline the full spec/ticket text or the full standards docs into the prompt — re-pasting already-fetched content into every prompt duplicates tokens. If the spec only exists as a plan-mode plan file or a ticket fetched earlier, save it to a file path first (or pass the ticket ID and let the agent fetch it).

Tell every agent: read the full new version of each non-trivial changed file (skip generated files, lockfiles, snapshots), not just the hunks — in PR mode via `gh api "repos/<OWNER>/<REPO>/contents/<path>?ref=<headRefName>" --jq '.content' | base64 -d` or locally if checked out on that branch. Each finding must carry `path:line` and a severity tag from the scale above.

**Standards sub-agent prompt** — include:

- The diff command/file and commit list.
- The standards-source file paths from step 3.
- The brief: "Report every place the diff violates a documented standard, as `<severity> path:line — problem. fix.` Cite the standard (file + rule). Distinguish hard violations from judgement calls. Skip anything tooling enforces. Under 400 words."

**Spec sub-agent prompt** — include:

- The diff command/file and commit list.
- The spec path (or ticket ID to fetch) — not its full text.
- The brief: "Report, as `<severity> path:line — problem. fix.`: (a) requirements the spec asked for that are missing or partial; (b) behaviour in the diff that wasn't asked for (scope creep); (c) requirements that look implemented but where the implementation looks wrong. Quote the spec line for each finding. Under 400 words."

**Impact sub-agent prompt** — include the diff file and commit list, the changed `file:line`s, the path to [impact.md](impact.md), and the brief: "Run the five checks and return the Output format in impact.md."

**Bugs sub-agent prompt** — include the diff file and commit list, the sub-repo `CLAUDE.md` paths, the path to [bugs.md](bugs.md), and the brief: "Run the six checks and return the Output format in bugs.md." Do **not** pass the spec or ticket.

**UI sub-agent prompt** — include the diff file and commit list, the changed `file:line`s, the path to [ui.md](ui.md), and the brief: "Run the six checks and return the Output format in ui.md."

### 6. Aggregate

Open with a `## Context` block, for the user only (never posted to GitHub):

- What the ticket was trying to solve and what the change does about it, in plain English. If a technical term is unavoidable, say what it does in the same breath. **4–5 sentences max**, and only for genuinely complex work; a small change gets one or two.
- **Key files** — three or four at most, one short line each on what the file is for. Skip tests, lockfiles, `openapi.json` and anything mechanical unless the change lives there.
- Source it from the PR body (PR mode), the spec, and the commits. If those are thin, say what the code does rather than guessing at intent.

Then present the reports under `## Standards`, `## Spec`, `## Impact`, `## Bugs` and `## UI` headings (skipped axes get their one-line result), verbatim or lightly cleaned. Do **not** merge or rerank findings across axes (see _Why separate axes_).

End with a one-line summary: findings per axis by severity, the worst issue _within each axis_, and the Impact verdict (confined / cross-cutting / skipped); Bugs and UI show findings or `skipped`. If there are no 🔴/🟠 findings, say so explicitly.

In PR mode, number every finding continuously across all axes (1, 2, 3…) so the user can pick which to post. **Areas to regression-test** and **Eyeball in the app** are context, not postable findings.

### 7. PR mode only — post what the user picks

This report is the only review shown — do not print a second GitHub draft. Ask which findings to post (`post 1,3,5`, `post all`, or `skip`) and STOP. Then read [github-review.md](github-review.md) and follow it to post only the picked findings as a `COMMENT` review (never `APPROVE` / `REQUEST_CHANGES`).

## Why separate axes

A change can pass one axis and fail another:

- Code that follows every standard but implements the wrong thing → **Standards pass, Spec fail.**
- Code that does exactly what the ticket asked but breaks the project's conventions → **Spec pass, Standards fail.**
- Code that is clean and on-spec but changes timing a sibling feature depends on → **Standards + Spec pass, Impact fail.**
- Code that does what the ticket asked but crashes on an empty list → **Spec pass, Bugs fail.**
- Code that works and follows the lint rules but ships a panel that is unreadable in the other theme → **Standards pass, UI fail.**

Reporting them separately stops one axis from masking the other.
