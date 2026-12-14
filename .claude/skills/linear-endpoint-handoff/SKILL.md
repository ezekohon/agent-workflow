---
name: linear-endpoint-handoff
description: Post an API-reference comment for a new or changed HTTP endpoint to its Linear ticket — path, params, example request/response, and error codes. Sibling of `linear-qa-handoff` (that one is a QA verification checklist; this one is a usage/contract reference for whoever consumes the endpoint). Use after shipping an endpoint, when the user says "post the endpoint reference / API docs to Linear", "document the endpoint on the ticket", "endpoint handoff", or invokes `/linear-endpoint-handoff`.
---

# Linear Endpoint Handoff

Post an **API-reference** comment to the Linear ticket for a new/changed HTTP endpoint. Audience is the consumer (frontend dev, an MCP/agent author, an integration partner) who needs the contract — not the QA checklist (that's `linear-qa-handoff`, which pairs with this one).

## When to run

- After an endpoint is added or its contract changes and it's ready to be consumed.
- When the user invokes `/linear-endpoint-handoff` or asks to "document the endpoint on Linear / post API reference / endpoint contract to the ticket".
- Often runs right after `linear-qa-handoff` — a ticket can have both: the QA comment (how to verify) and this one (how to call it). They are separate comments; do not merge them.
- Skip silently if no Linear ticket can be resolved AND the user did not explicitly ask.

## Inputs needed

1. **Endpoint** — method + path (e.g. `POST /api/database/query/rows`). If several endpoints changed, confirm which one(s) with the user; post one API-reference comment per endpoint.
2. **Linear ticket ID** (e.g. `PROJ-1361`) — resolve via the fallback chain below.
3. **Contract source** — the endpoint's request/response schemas, router decorator, docstring, and `openapi.json`. Derive facts from these; never invent params, defaults, or status codes.

## Ticket resolution (fallback chain)

Try in order, stop at first hit:

1. **Branch name** — `[A-Z]{2,}-\d+` from `git rev-parse --abbrev-ref HEAD` (e.g. `proj-1361-...`, `feat/ENG-123-foo`). Note the merged branch may already be gone — fall through if so.
2. **PR title / body** — same regex against the PR that shipped the endpoint (`gh pr view`).
3. **Recent commit messages** — same regex against `git log` for the endpoint's files.
4. **Ask the user** — "Which Linear ticket is this endpoint for? (e.g. PROJ-123)". Accept "skip" to abort.

Verify the resolved ID with the Linear MCP `get_issue` (see MCP note). If it 404s, fall through to the next step.

## Gather the contract (accuracy first)

Read the real source before drafting — do NOT reconstruct from memory:

- **Router decorator** — method, path, `tags`, `summary`, `status_code`, and the auth dependency (router-level or per-route). Confirm whether auth is required and how (session, bearer, none).
- **Request schema** (Pydantic model / query params) — every field's **exact** type, whether required, its **default**, and constraints (`ge`/`le`/`max_length`/`Literal` enums). Note any server-side clamping done in the service (a value can be accepted by the schema but capped later — document both).
- **Response schema** (`response_model`) — every field and its type/meaning.
- **Error behavior** — walk the endpoint + service for each `HTTPException` / status it can raise, plus framework defaults (401 auth, 422 body validation).
- **`openapi.json`** — cross-check the committed schema matches what you describe.
- Prefer real, runnable example values (real table/column names, realistic geometry, etc.). If you have a live example from testing, use it.

## Comment shape (API reference)

Markdown body. Omit any section with nothing real to say; never pad. Keep examples copy-pasteable. Template (the outer fence below is only to show the shape — post the rendered Markdown, not the fence):

````md
## API reference — `<METHOD> <path>`

<One-line description of what it does and returns.> <Auth line: required? how?>

### Request <body | query params>
| Field | Type | Default | Notes |
|---|---|---|---|
| `<name>` | `<type / enum>` | `<default or — (required)>` | <constraints, clamping, gotchas> |

### Response `<200>`
| Field | Type | Notes |
|---|---|---|
| `<name>` | `<type>` | <meaning> |

### Example — request
```http
<METHOD> <path>
Content-Type: application/json

{ ...realistic body... }
```

### Example — response `<200>`
```json
{ ...realistic response... }
```

### <Variant params>   (only if a mode/enum/flag param changes the shape)
- `<value>` → <effect on the response>

### Error responses
| Status | When |
|---|---|
| `<code>` | <trigger> |

### Notes
- Pagination / ordering / rate-limit / timeout constraints.
- Data or env prerequisites (grants, env vars, feature flags).
- Related or sibling endpoints, and anything intentionally out of scope.
````

## Workflow

1. Identify the endpoint(s) and resolve the ticket ID.
2. Gather the contract from the real source (section above).
3. `get_issue` on the ticket to confirm it exists and pull title/status for context.
4. **Dedup:** `list_comments` on the issue and scan for an existing API-reference comment for the **same** `<METHOD> <path>` (match the ``## API reference — `<METHOD> <path>` `` header or the path string). If found, plan to **update** it (pass its `id` to `save_comment`), not post a duplicate.
5. Draft the comment. Show it to the user and ask "post to `<TICKET-ID>`? (y / edit / skip)" — unless the user pre-authorized posting in the current prompt.
6. On confirm: `save_comment` with `issueId: "<TICKET-ID>"` (and `id` when updating) and `body: <markdown>`.
7. Report back: ticket URL + comment id + one-line confirmation.

## MCP note (Linear)

- Tools are the Linear MCP: `mcp__claude_ai_Linear__get_issue`, `mcp__claude_ai_Linear__list_comments`, `mcp__claude_ai_Linear__save_comment`. Load them with ToolSearch first if they aren't already available.
- Send the `body` as real Markdown with literal newlines — do not escape newlines or special characters.
- The workspace may show **two** Linear connectors (`Linear` and `claude.ai Linear`); `claude.ai Linear` is the one that has worked here. Both require the connector to be **authenticated** — a non-interactive session cannot run the OAuth flow.
- Do **not** hardcode an MCP server UUID; resolve tools by name via ToolSearch.

## Rules

- One API-reference comment per endpoint per ticket — update the existing one instead of duplicating (see Dedup).
- This comment is the **contract/usage** doc; keep the QA verification checklist in `linear-qa-handoff`. Don't duplicate the checklist here.
- Never change ticket status, assignee, or labels. Comment only.
- Never invent fields, defaults, or status codes — every value must come from the schema/router/service/openapi. If something is unknown, read it or leave it out.
- All comment text in **English**, even when the conversation is in another language (matches the ticket-language convention).
- Do not `@`-mention anyone unless the user explicitly named them.
- Posting to Linear is a side effect on a shared system: confirm before posting unless the user pre-authorized it in the current prompt.

## Failure modes

- **Linear MCP unavailable / not authenticated** → tell the user it needs authorizing (claude.ai connector settings, or `/mcp` in an interactive session), then print the drafted comment for manual paste. Do not ask for auth codes/tokens.
- **Ticket ID ambiguous / multiple endpoints** → list candidates and ask the user to pick before posting.
- **`save_comment` errors** → quote the exact error; do not retry blindly.
