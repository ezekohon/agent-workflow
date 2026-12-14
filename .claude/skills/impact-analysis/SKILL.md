---
name: impact-analysis
description: Investigate only the blast radius of a code change — one already made in this session, or someone else's PR/branch against its base (usually staging) — for whether it can affect other features, flows, or callers beyond what it was written to fix. Read-only, no edits. `/code-review` already runs this as its Impact axis; use this standalone when the user asks only "does this affect anything else", "what's the blast radius", "could this break other features", or wants an impact check without a full review.
---

# Impact Analysis

Standalone run of the **Impact** axis of `code-review`. Read-only — no edits, no commits. If a full review is wanted, run `/code-review` instead; it includes this.

## Workflow

1. **Identify the diff.**
   - **Own session change**: `git diff` (or the hunk the user points to). Read the actual change, don't guess.
   - **PR review**: get the base branch (`gh pr view <n> --json baseRefName,headRefName`, or ask — don't assume `staging`), then diff the merge-base: `git diff $(git merge-base origin/<base> <head>) <head>` (or `gh pr diff <n>`). Note the PR author and number in the verdict; don't imply the change is your own.

2. **Scope the sub-repo(s).** Read each touched sub-repo's `CLAUDE.md` for architecture conventions (state layering, shared stores).

3. **Run the checks** in [../code-review/impact.md](../code-review/impact.md): Gate, then one `Explore` agent per touched sub-repo, then its Output format. Since the user asked for impact explicitly, still run the agent if the gate is borderline.
