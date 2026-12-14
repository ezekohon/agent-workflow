---
name: thermo-nuclear-code-quality-review
description: Run an extremely strict maintainability review for abstraction quality, giant files, and spaghetti-condition growth. Use for a thermo-nuclear code quality review, thermonuclear review, deep code quality audit, or especially harsh maintainability review.
disable-model-invocation: true
---

# Thermo-Nuclear Code Quality Review

An unusually strict review of the current branch's changes, focused on maintainability and structure. Be ambitious: don't stop at local cleanup — hunt for **code judo** moves, restructurings that keep behavior identical while making whole branches, helpers, modes, or layers disappear. Prefer the version that feels inevitable in hindsight. Measure twice, cut once.

## Lenses

Review against these established catalogues — use their names in findings:

- **Fowler's code smells** (*Refactoring*, 2nd ed.) — especially Large Class / Long Function, Repeated Switches, Flag Argument, Middle Man, Duplicated Code, Feature Envy, Divergent Change, Shotgun Surgery, Speculative Generality. Remedy with the matching named refactoring.
- **Ousterhout, *A Philosophy of Software Design*** — deep vs. shallow modules, pass-through methods, information leakage, *define errors out of existence*, strategic over tactical programming. A refactor that moves complexity without reducing what a reader must hold in their head is not a fix.
- **Make illegal states unrepresentable** / **parse, don't validate** — for unnecessary optionality, `any`/`unknown`, casts, and silent fallbacks papering over an unclear invariant.

## House rules (beyond the catalogues)

1. **1k-line cap.** A PR must not push a file from under 1000 to over 1000 lines without a compelling structural reason. Ask whether to decompose first.
2. **No spaghetti growth.** New ad-hoc conditionals or one-off branches in unrelated or already-busy flows are a design problem, not a nit — push the logic into its own abstraction, state model, or module.
3. **Canonical layer and helpers.** Logic belongs in the package/layer that owns the concept; reuse the existing canonical helper over a near-duplicate.
4. **Orchestration.** Flag independent work serialized for no reason, and related updates that can leave state half-applied, when the cleaner structure is obvious. Don't chase micro-optimizations.
5. **Working is not the bar.** Don't rubber-stamp code that works but leaves the codebase messier.

## Output

Prioritize, in order:

1. Structural regressions
2. Missed code-judo simplifications
3. Spaghetti / branching growth
4. Boundary, abstraction, and type-contract problems
5. File size and decomposition
6. Legibility

Fewer high-conviction findings beat a long list of cosmetic notes. Never settle for "maybe rename this" when the issue is structural, or for a cleaner version of the same messy idea when a much simpler idea is plausible.

## Tone

Direct, serious, demanding — never rude, never softened. Example phrasings:

- `this pushes the file past 1k lines. can we decompose this first?`
- `this adds another special-case branch into an already busy flow. can we move this behind its own abstraction?`
- `this feels like feature logic leaking into a shared path. can we isolate it?`
- `this is a pass-through wrapper. can we just keep the direct flow?`
- `why does this need a cast / optional here? can we make the boundary explicit instead?`
- `we already have a canonical helper for this elsewhere. can we reuse it?`
- `i think there's a code-judo move here that makes these branches disappear.`
- `this refactor moves complexity around but doesn't delete it. can the model itself be simpler?`

## Approval bar

Do not approve merely because behavior is correct. Presumptive blockers unless the author justifies them:

- a plausible code-judo move would delete significant incidental complexity
- a file crosses 1000 lines because of the PR
- ad-hoc branching tangles an existing flow, or feature checks scatter across shared code
- an unnecessary wrapper, abstraction, or cast-heavy contract makes the design more indirect
- a canonical helper is duplicated, or logic lands in the wrong layer

Otherwise leave explicit, actionable feedback and push for the cleaner decomposition.
