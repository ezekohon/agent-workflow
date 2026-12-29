---
name: do-magic
description: "Fully autonomous ticket-to-PR pipeline for a well-spec'd Linear ticket — investigate, implement (branch + code-review incl. impact), ship-it (verify gate + PR + QA handoff), then a narrated video walkthrough of the feature. Never stops for human input; makes reasonable calls and proceeds. Use when the user says \"do magic\", \"/do-magic\", \"just do it end to end\", or hands over a well-defined Linear ticket and wants a PR out the other end with no check-ins."
---

# Do Magic

Runs the ticket workflow (`docs/WORKFLOW.md`) unattended:

**/investigate → /implement → /ship-it → video walkthrough**

Branching and `/code-review` run inside `/implement`; `/verify`, `/pr` and
`/linear-qa-handoff` run inside `/ship-it`. Don't run them separately.

This skill removes every human checkpoint the underlying skills pause at.
Only use it on a ticket that is already well-spec'd (clear acceptance
criteria, no open design questions). It never asks the user to resolve
ambiguity; it picks the most reasonable interpretation and keeps going.

## Workflow

Artifacts go in each sub-repo's `.git/agent/<TICKET-ID>/` — get the folder with
`python3 "${CLAUDE_SKILL_DIR}/../../scripts/artifacts.py" dir --repo <sub-repo> --ticket <TICKET-ID>`.

### Step 1 — Investigate (no plan-mode gate)

Do what [investigate](../investigate/SKILL.md) does, minus the interactive
parts:

- Fetch the ticket via Linear MCP `get_issue`.
- Decide which sub-repo(s) it touches; read that repo's `CLAUDE.md`.
- Delegate codebase search to `Explore` agents (one per sub-repo, in parallel).
- Synthesize root cause / gap (file:line, each claim labeled **Confirmed** or
  **Hypothesis**), approach, files touched.

**Skip `EnterPlanMode`/`ExitPlanMode`** — the plan is for yourself. Resolve
open implementation-detail questions yourself, picking what best matches
existing codebase patterns, and note each call for the final report. If the
ticket is genuinely underspecified (no acceptance criteria, contradictory
requirements), stop and report — don't guess product intent.

Write the plan to `plan.md` in each in-scope sub-repo's artifact folder, as
`/investigate` would after approval.

### Step 2 — Implement

Run [implement](../implement/SKILL.md) for the ticket. It loads `plan.md`,
branches (`feat/` or `fix/<TICKET-ID>-<slug>` off `origin/staging`;
`hotfix/` off `origin/main` only if the ticket is explicitly a hotfix),
builds with `/tdd` at agreed seams, runs `/test-coverage` + full suite, then
`/code-review`. Apply code-review fixes yourself — don't ask which findings
to act on (fix real bugs and spec mismatches, skip pure style nits).

Code-review's **Impact** axis saves `impact.md`. If **cross-cutting** with a
real risk, fix it and re-run `/code-review`. Out-of-scope issues it finds:
don't fix — list them in the final report as follow-up tickets.

### Step 3 — Ship it

Run [ship-it](../ship-it/SKILL.md) end-to-end: `/verify` gate (writes
`verify.md`; stop on blockers you can't fix — never "skip verify"), commit,
push, PR (body via `/pr`; base `staging` + Squash, or `main` + Merge Commit
for hotfixes), Linear QA handoff. This invocation is the user's
authorization to commit, push and post the Linear comment — don't pause to
confirm.

### Step 4 — Video walkthrough

Every finished ticket ends with a narrated video for the user: what the
feature is, the screens, and what changed. Do it once the PR is open, without
asking.

1. **Write the scenes** in a `scenes.mjs` in your scratch folder; the format is
   at the top of the recorder script. 1–3 minutes, in this order:
   - a slide: the problem, and what is different now
   - the feature used for real, start to finish; the screen before the change
     too when it can still be shown
   - a slide: what changed in the code, by file and in plain words
   - a slide: what is not covered, and what to look at in review
   Narrate in the language the user writes in, for someone who has not read
   the ticket or the diff. No screens to show (backend only) → show the real
   output on slides instead.
2. **Run the app** from the branch on a free local port against a local test
   database with made-up data, never production or real people's data. Reuse
   the repo's e2e setup and personas. Open the pages once in `setup` so
   compiling is not on camera, and undo settings in `teardown`.
3. **Record**, from the repo being shipped:
   `node "${CLAUDE_SKILL_DIR}/../../scripts/record_walkthrough.mjs" <scenes.mjs> <artifact-folder>/walkthrough.mp4`
4. **Look at it before sending**: make a contact sheet
   (`ffmpeg -i walkthrough.mp4 -vf "fps=1/4,scale=480:-1,tile=6x6" -frames:v 1 sheet.png`)
   and check every scene is there, readable and free of error pages. Fix and
   record again if not.
5. **Put it at the top of the PR description.** `gh` uploads it and turns the
   reference into an inline player; keep the rest of the body as it is. From
   the artifact folder:
   ```bash
   { printf '## Walkthrough\n\n![Walkthrough](./walkthrough.mp4)\n\n'; gh pr view <pr-url> --json body -q .body; } > pr-body.md
   gh pr edit <pr-url> --body-file pr-body.md --attach ./walkthrough.mp4
   ```
   Replacing an earlier video → drop its `## Walkthrough` section first. Then
   read the body back and check it holds a `user-attachments` link. No
   `--attach` in this `gh` → leave the PR as it is and say so in the report.
6. **Send the file** to the user too (`SendUserFile` when available, else its
   full path). Never commit it or upload it anywhere but the PR. Stop the
   server you started.

If recording fails after a real attempt, the PR still stands: say in the
report that there is no video and why.

### Step 5 — Report

One line each: ticket, sub-repo(s), branch, implementation calls made
without asking, impact verdict, verify result,
PR URL, the video, suggested follow-up tickets (not created). Flag anything you'd
normally have asked about but decided autonomously.

## Rules

- No `AskUserQuestion`, no `ExitPlanMode` wait, no "should I proceed?" —
  pick the reasonable default and keep moving.
- Stops the run: a ticket too underspecified to implement correctly, or
  `/verify` blockers you can't fix. Report and halt.
- Never push to a base branch (`/ship-it` + `guard_git.py` enforce it).
- No AI attribution in commits, PRs or Linear comments.
- Don't create follow-up Linear tickets — suggest them in the report.
