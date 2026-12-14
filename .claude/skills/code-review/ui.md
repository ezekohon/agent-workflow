# UI / design-guideline checks

**UI** axis of `code-review`. Question: does new or changed UI follow the client design system, and does it hold up in both themes and every state? Static review only — it reads code, it cannot see the render.

## Gate

Run only when the diff touches the client UI source files with JSX or `className` changes (`.tsx`, `.jsx`, `.css`, `theme.css`/`global.css`). Otherwise report `UI: skipped (no client UI changed)`. Backend, server, CLI, hooks/stores/utils with no JSX, and test-only diffs skip.

## Agent

One `Explore` agent. Give it the diff file, the changed `file:line`s, the client's `CLAUDE.md` and coding-standards doc (Design System, Design tokens, Button, Icons, React Components). Skip what tooling already enforces — ESLint `design-system/*` rules, `lint:buttons`, `themes.test.ts`. Hunt the **convention only** rows and what lint cannot see:

1. **Component choice** — `PanelHeader` for headers, `ConfirmDialog` for blocking dialogs, `EmptyState`, `LoadingOverlay`, `toast` vs `Alert` for errors (error copy: short human sentence as message, raw exception as `description`), `MultiSelectList`, `DataTable` / `Table*`, `FontAwesomeIcon`. Is there an existing component in `@/components/common` that does this, with new markup written instead?
2. **Theme-awareness** — semantic tokens only; no `text-white`/`bg-white`/`black`, ramp shades, or inline hex that would not flip with the theme (including inside `style={{}}`, SVG fills, canvas/map style objects, `rgba()` strings). `DataTable` defaults to the fixed light palette: new tables must pass `variant="dark"`. Name every spot that would look wrong in the other theme.
3. **States** — each new data-driven view has loading, empty, and error states, not just the happy path; disabled and selected states use `data-selected` / `disabled`, not ad-hoc classes.
4. **Accessibility basics** — controls have an accessible name (`Label`, `aria-label`, visible text), icon-only buttons have `aria-label`, interactive elements are `Button` or real controls (not `div onClick`), keyboard and focus reachable, dialogs trap and restore focus, no information carried by color alone.
5. **Layout robustness** — long text and many-item lists (truncate/wrap/scroll), narrow panel widths, `z-*` tokens, positioning left to the caller per the `Surface` note, no fixed pixel sizes that break the dock.
6. **Consistency** — spacing, radius, elevation, and typography match neighbouring panels; copy tone matches existing labels.

Only code this diff wrote or changed. Every finding needs `file:line`, the rule (`CODING_STANDARDS.md` section) or the concrete failure scenario. Read-only.

## Output

- One line per finding: `<severity> path:line — problem (rule/section). fix.` using the code-review scale. A broken-in-one-theme screen or an inaccessible control is 🟠; an avoidable bespoke component is 🟡.
- Label each **Confirmed** (code plainly violates the rule) or **Hypothesis** (depends on how it renders).
- **Eyeball in the app** — short list of screens/states, each to check in light and dark, that static review cannot settle. QA handoff uses it.
- If nothing found, say `UI: no findings`. Under 400 words.
