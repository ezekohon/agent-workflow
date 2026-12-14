# Worked example: React client (Vitest + RTL + MSW)

Illustrative — adapt paths and names to your client. For other sub-projects, check for an equivalent harness before assuming any of this applies.

## Stack

- Vitest + MSW, no `@testing-library/jest-dom` — assert with plain RTL queries (`getByText` throws if missing; `queryByText` returns `null`). No `.toBeInTheDocument()`.
- Run: `cd client && npx vitest run <path>` (single file) or the client's full-suite script.
- Naming: `*.test.ts(x)` for unit, `*.integration.test.tsx` for integration.

## Existing harness — reuse, don't reinvent

- `client/src/test/integration/renderWithProviders.tsx` — render helper, re-exports RTL.
- `client/src/test/integration/resetStores.ts` — `resetIntegrationStores()`, call in `afterEach`. Also clears module-level caches (stale ids make assertions flaky otherwise).
- `client/src/test/integration/fake<Sdk>Controller.ts` — fake third-party SDK instance, for tests that need one.
- `client/src/test/integration/handlers/*.ts` — one file per backend endpoint family (e.g. `userHandlers.ts`). If the endpoint you need has no handler yet, add one here following the existing pattern: `http.get("*/api/...", () => HttpResponse.json({...}))` — the `*` origin wildcard matters, don't hardcode a host.
- `mswServer` from `@/test/setup` — `mswServer.use(yourHandler())` inside the test/`beforeEach`.

## Rendering components that need auth/permissions

`usePermissions` / `useAuth` throw ("must be used within an AuthProvider") outside a real auth context. If the component under test calls them directly or renders a sibling that does:

```ts
vi.mock("@/hooks/usePermissions", () => ({
  usePermissions: () => ({ canEdit: false, canCreate: false }),
}));
```

Sibling components mounted unconditionally (e.g. a popup that always renders edit panels and modals regardless of their own `isOpen`) that pull in auth transitively — stub them to `() => null` the same way, scoped to the test file, and say so in the report ("stubbed X, Y because they're auth-gated and irrelevant here").

## Module boundaries (`client/CLAUDE.md`)

`utils/` must stay pure (no React, no stores, no network) — a unit test on a `utils/` function should never need MSW or a store. If you find yourself wanting to mock a store inside a `utils/*.test.ts` file, the test belongs at the `stores/` or `components/` level instead.

## Writing MSW fixtures

Prefer trimmed **real** response shapes over invented ones — check `client/src/test/contracts/openapi.json` or an existing handler in the same family for the actual field names/casing the backend returns. Backend/third-party data is often inconsistent (duplicate keys, mixed casing) — if that's relevant to the bug, encode it in the fixture rather than a clean invented example.

## Verifying a test actually fails (step 5 of SKILL.md)

```bash
# 1. break it
git diff <file>   # confirm you know exactly what you changed
npx vitest run <test-file>   # confirm RED, for the expected reason
# 2. revert
git checkout -- <file>       # or manually undo the edit
npx vitest run <test-file>   # confirm GREEN
git status --short <file>    # confirm no diff left behind
```

## Staging

```bash
git status --short
git add <new-test-file> <new-handler-file>   # never -A / .
```
