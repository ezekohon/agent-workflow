# PR mode — post the picked findings as a GitHub review

Loaded by `code-review` in PR mode, after the user picked which numbered findings to post. The review is **submitted directly** on GitHub as a `COMMENT` review — no pending draft, no approve/request-changes verdict, and no second draft printed for approval.

## Tone — important

All review content (line comments + summary) must follow these rules:

- **English only.**
- **Terse — two sentences maximum, at every severity.** A Blocker gets the same budget as a nit. One sentence for the problem, one for the fix; often a single sentence or a single question is enough. Cut framing tails like "Asking because…", "Want to confirm…", "For typical cases this is fine, but…". Say the thing and stop.
  - The only exception: the problem or the fix genuinely isn't self-evident and needs the extra explanation to land. Going long because you *can* explain more is not that case.
  - The evidence behind a finding — what you read, what you ruled out, why you're sure — goes in the chat report, not in the pushed comment.
- **Collaborative, not judgmental** — but calibrate assertiveness to severity. Collaborative ≠ soft. Don't water down a real defect into a question.
  - **🔴 Blocker / 🟠 Major** — be assertive. State the impact, then give a direct directive. Do NOT phrase a Major as "Worth…?" / "Could we…?" / "Is it intentional…?" — that reads as optional when it isn't. Name the consequence and say what to do.
    - ✅ "This leaves `resolved_pid` None on any SOQL failure, which skips the Lead + salemap insert (L961). Resolve PID with its own minimal query first, then enrich separately."
    - ✅ "`user_input` flows unescaped into the query here — SQL injection. Parameterize it."
    - ❌ "Worth resolving PID separately so a failure can't cost it?" (too soft for a Major)
    - Assertive ≠ long. Impact then directive, still inside the two sentences.
      - ✅ "This check also blocked non-editable layers, and nothing replaces it — the endpoint never validates `layer_name`. Any authenticated user can now write to any `vectors.*` table; add `check_layer_is_editable` in the endpoint."
      - ❌ Same finding, but walking through what `get_lock_status` used to return, which caller was reached next, and what the downstream helper does or doesn't validate. (the author can read the code — one sentence of impact is enough)
  - **🟡 Minor / ⚪ Nit** — suggestions or questions are fine.
    - ✅ "Could we extract this into a helper? It's repeated in `foo.ts` too."
    - ✅ "Is this intentional? Null case falls through silently."
    - ✅ "Worth a Set here — lookup is O(n) per iteration."
  - Never judgmental at any severity: ❌ "This is wrong." ❌ "Bad pattern. Refactor."
- **Ask when unsure** — for a Minor/Nit, asking is fine. But if you've confirmed a real Blocker/Major, assert it and state the fix; don't hide certainty behind a question. If genuinely unsure whether a Major is real, verify it (read the surrounding code) before downgrading it to a question.
- **Reference the code, don't restate it.** Don't paraphrase what the line does — the reader can see it.
- **No emojis, no AI-tells**, no "As an AI..." phrasings, no "I noticed that...". Write like a thoughtful teammate.
- **Don't compliment to soften.** Skip "Great work overall, but...". Just say the thing.

## Steps

### 1. Read the pick
Only `post <numbers>` (e.g. `post 1,3,5`) or `post all` approves posting. `skip` → do nothing on GitHub, confirm "nothing pushed." Anything else — "ship it", "ok", "lgtm", another skill's trigger — is NOT approval: ask what they meant and re-offer the choices.

### 2. Convert the picked findings
Rewrite each picked finding as a line comment following the tone rules above: `path`, `line` (new version, right side), `side` (`RIGHT` default, `LEFT` for removed code), `body`. The severity icon is local-only — strip it. Add a summary body only if a picked finding doesn't fit on a line (cross-cutting concern, conflict warning); never one that restates the inline comments.

### 3. Submit the review
Use the GitHub API to create and submit the review in one call with `"event": "COMMENT"`.

The severity icon is local-only — do NOT include it in any `body`. Build a JSON file at `/tmp/review-<N>.json`:
```json
{
  "commit_id": "<headRefOid>",
  "body": "<summary>",
  "event": "COMMENT",
  "comments": [
    {"path": "...", "line": 42, "side": "RIGHT", "body": "..."},
    ...
  ]
}
```

Post it:
```
gh api -X POST "repos/<OWNER>/<REPO>/pulls/<N>/reviews" \
  --input /tmp/review-<N>.json
```

Always `"event": "COMMENT"` — never `APPROVE` or `REQUEST_CHANGES`; that verdict is the user's call. Omitting `event` would leave it pending, which we don't want. Don't use `gh pr review` — it can't attach line comments.

After posting, print the review URL: `https://github.com/<OWNER>/<REPO>/pull/<N>/files` and confirm: "Review posted."

## Edge cases

- **Line not in diff**: GitHub rejects line comments on lines not in the PR's diff. If a finding refers to surrounding code, either move it to the summary body or anchor it to the nearest changed line and reference the actual line in the comment text.
- **Multi-line comments**: include `start_line` + `start_side` alongside `line`/`side` if the comment spans a range.
- **422 "body can't be blank"**: GitHub docs list `body` as required for `COMMENT`. If the summary is empty and the call is rejected, retry with a one-line body (e.g. "See inline comments.").
- **404 / no access**: say so, suggest `gh auth refresh -s repo`.
- **Already have a pending review on this PR**: GitHub allows only one pending review per user per PR. Detect via `gh api "repos/<OWNER>/<REPO>/pulls/<N>/reviews" --jq '.[] | select(.user.login == "<me>" and .state == "PENDING")'` and ask whether to discard it (`DELETE /reviews/<id>`) before posting, since the create call fails while one exists.
- **Already submitted a review**: that's fine — a new review can coexist. Just mention it.
