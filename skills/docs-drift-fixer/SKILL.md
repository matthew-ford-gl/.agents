---
name: docs-drift-fixer
description: "Compares a repo's docs and root markdown files with the actual code, pipelines, infrastructure, and recent merges, then fixes drift in focused docs-only PRs, with auto-complete when the PR is docs-only. Use when asked to update or sync docs, fix stale README or runbook content, check documentation drift, or run the documentation bot. Not for: writing new architecture decisions (use adr-drafter), process or policy documents (use itsm-security-docs), prose polish (use prose), or editing agent instruction files such as SKILL.md (use writing-for-agents)."
argument-hint: "[docs path or feature area] (empty = full docs sweep)"
---

# Docs Drift Fixer

Scope: `$ARGUMENTS`

Make the written guidance match the repo as it is now. Documentation describes what exists; never document code, flags, or commands you cannot find.

## 1. Prepare

Follow `bot-pr-lifecycle` sections 1 and 2 (gate the run, isolated worktree, baseline). Use the branch prefix `docs/drift`. Read the repo's markdown lint config and lint command; the baseline is that command run on the untouched docs, which replaces the build and test baseline for a docs-only run.

Complete when the run is allowed by the gate, the worktree exists, and the lint baseline is recorded (or the gate stopped the run).

## 2. Build the ground truth

Gather, read-only, what the docs should reflect:

- the tracked file tree and project layout;
- merged changes since docs were last touched (`git log --since` or `git log $(git log -1 --format=%H origin/<default> -- <in-scope docs>)..origin/<default>` on code paths);
- pipeline definitions, IaC, container files, and package scripts (commands and flags that really exist);
- configuration keys and environment variables read by the code;
- supported platforms, versions, and entry points.

Complete when each documented area in scope has a list of current facts and their source files.

## 3. Find drift

Read each in-scope doc and mark: wrong (contradicts the code), stale (describes removed things), missing (feature with no mention), broken (dead link or nonexistent path or command). Extract each repo-relative path, command, and config key a doc mentions and check it exists.

Handling by type:

- **Accepted ADRs** are binding history: never rewrite them. Flag a stale ADR to the human instead.
- **Intent or policy statements** (why a decision was made): flag, do not change.
- **Generated docs**: fix the generator input, not the output, or flag it.

Complete when every finding has the doc location, the contradicting evidence, and a proposed edit, or no drift was found (report that and stop).

## 4. Fix and verify

1. Edit existing docs in their existing voice and structure; create a doc only for a feature with zero coverage, and link it from the nearest index.
2. Keep each PR to one coherent area so it reviews quickly. Open one PR per area, queued one at a time.
3. Run the markdown lint and any link checker the repo has. Re-check every path and command you wrote.
4. Confirm the change is docs-only: `git diff --name-only origin/<default>` lists only documentation files (`*.md`, `*.mdx`, and images under the repo's docs directory). Anything else, including scripts or config under `docs/` and generator inputs, disables auto-complete.

Complete when lint is clean or equal to baseline and the diff is docs-only. If any non-doc file changed, auto-complete is not allowed for this PR.

## 5. PR and hand over

Follow `bot-pr-lifecycle` sections 3 to 5. Auto-complete is allowed only for a docs-only PR that passed step 4, and do not run `review-pr` or request a separate review pass for it. The PR description lists each file with a one-line change summary, then the flagged items needing a human decision. Do not edit flagged items.

Complete when the PR is reported ready or blocked, with flagged items listed.
