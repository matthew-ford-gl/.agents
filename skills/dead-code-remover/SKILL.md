---
name: dead-code-remover
description: "Finds dead code in one repo, proves every candidate is unreferenced, and removes a verified batch in a single PR with per-item evidence. Use when asked to remove dead or unused code, clean up unreferenced files, methods, classes, exports, or flags, or run the dead-code bot. Not for: code-quality or SOLID audits (use quality-audit), architecture review (use architecture-audit), unused or outdated packages (use dependency-updater), or validating someone else's dead-code claims without removing them (use investigate-repo)."
argument-hint: "[path or project scope] (empty = whole repo)"
---

# Dead Code Remover

Scope: `$ARGUMENTS`

Remove code only when absence of use is proven. A wrong removal costs more than a missed one, so unproven candidates are listed, never deleted. Work only inside the current repo.

## 1. Prepare

Follow `bot-pr-lifecycle` sections 1 and 2 (gate the run, isolated worktree, baseline). Use the branch prefix `chore/dead-code`. Auto-complete is not allowed for this skill; the human reviews the removal list in every PR, and review-thread rework follows `bot-pr-lifecycle` section 4 as normal.

Complete when the baseline build, lint, and test results are recorded.

## 2. Find candidates

Combine cheap tool signals with search; prefer the repo's own analyzers.

- **.NET:** compiler and analyzer rules for unused private members, locals, parameters, and usings (IDE0051, IDE0052, IDE0060, CS0169, CS0414), plus whole files no project item or reference reaches.
- **TypeScript or JavaScript:** `knip` or `ts-prune` if already present in the repo, otherwise exported symbols, files, and CSS classes with zero importers.
- **Other languages:** the stack's standard unused-code tool (for example `vulture`, `staticcheck`, or Rust's `dead_code` lint).
- **Any stack:** commented-out blocks, permanently-off feature flags, unreachable branches after constant conditions, orphaned test helpers and fixtures, stale scripts and pipeline templates.

Do not add a new tool to the repo; run it ad hoc or fall back to search.

Complete when each candidate has a path, a symbol, and the signal that found it.

## 3. Prove absence

For each candidate, search the whole repo (code, config, IaC, pipelines, docs, scripts) for: the symbol and its string form, reflection and assembly scanning, dependency-injection conventions, serialization and model-binding names, routes and endpoint names, configuration keys, plugin or entry-point registries, and generated-code inputs. Check `git log -S<symbol>` for recent additions that signal work in progress.

Keep the candidate out of the batch, and list it as unverified, when any of these hold:

- it is part of a public or published library API, or a wire contract (schema, DTO, event);
- it is loaded by name, reflection, or convention you cannot fully enumerate;
- it is referenced only by its own tests and those tests cover other behavior too;
- it is documented in an ADR or runbook as intentionally retained, or was added in the last 30 days.

Code referenced only by tests written solely for it may go, together with those tests.

Complete when every candidate is `proven dead` with the searches run, or `unverified` with the reason.

## 4. Batch, remove, validate

1. Group related proven candidates into one batch a reviewer can read in one sitting (cap 15 removals unless the user says otherwise). Leave the rest for the next run.
2. Remove them, plus anything that becomes newly unused as a direct result, repeating until stable.
3. Run the build with the repo's warnings-as-errors settings, the lint or format check, and the repo's full test suite. Compare against the baseline: a new failure means restore that item and mark it unverified.

Complete when the batch builds, lints, and passes tests at least as well as the baseline.

## 5. PR and hand over

Follow `bot-pr-lifecycle` sections 3 to 5. The PR description holds a table: item, location, signal, searches run, and why it is safe. Add a second table of unverified candidates with the reason each was kept. Keep strictly one PR open at a time; do not use the parallel-PR allowance.

Complete when the PR is reported ready or blocked, with both tables included.
