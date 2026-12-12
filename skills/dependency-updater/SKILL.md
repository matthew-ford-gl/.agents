---
name: dependency-updater
description: "Brings a repo's dependencies up to date: bumps every minor and patch update across all ecosystems into one PR with auto-complete enabled, and, after asking permission, splits approved major upgrades into small per-family PRs with the code migrated and no auto-complete, left for human approval. Use when asked to update, patch, or refresh dependencies, get the repo up to date, run the dependency bot, or check for outdated packages. Not for: a read-only inventory with no PRs (run the outdated checks directly), fixing a specific CVE or runtime EOL (use the matching fix-*-vuln skill), bumping the repo's own version (use version-bump), or reviewing a dependency PR (use review-pr)."
argument-hint: "[path or ecosystem scope] (empty = whole repo)"
---

# Dependency Updater

Scope: `$ARGUMENTS`

Invocation authorises, for this run only: creating the worktree and branches, plain pushes of those branches, opening the PRs below, and enabling auto-complete on the minor/patch PR. Approval of major groups in this conversation authorises pushes and PRs for those groups only; with no answer possible, end the run after PR 1 and list the pending majors in the report. It does not authorise any other major-version work (section 4 asks first), auto-complete or approval on a major PR, force-pushes, merging, or editing registry security policies (`minimumReleaseAge`, audit settings, feed config).

## 1. Prepare

1. Follow `bot-pr-lifecycle` sections 1 and 2 (gate the run, isolated worktree). Use the branch prefix `chore/deps` for the minor/patch PR and `chore/deps-major` for major PRs; open major PRs from earlier runs do not count as active for the minor/patch PR. Also note the feed auth setup from `AGENTS.md`.
2. Detect ecosystems from manifests and lockfiles: NuGet (`*.csproj`, `Directory.Packages.props`), npm (`package.json`), pip or poetry, Maven or Gradle, Go, Terraform providers, GitHub or pipeline template refs, base images. Honour `$ARGUMENTS` as a narrowing filter.

Complete when the worktree exists on a clean branch and the ecosystems in scope are listed.

## 2. Inventory

1. Run each ecosystem's outdated check (`dotnet list <sln> package --outdated`, `npm outdated`, `pip list --outdated`, `terraform providers` plus registry lookup, and so on). Run independent checks in parallel.
2. If a private feed returns 401 or E401, mark that ecosystem `blocked: feed auth` and continue. Never read, print, or replace tokens; tell the human which feed needs a refreshed credential.
3. Classify each update by semver distance from the declared version: patch, minor, or major. Treat a prerelease-to-prerelease move as minor, and a jump to a prerelease from stable as skipped. Treat a framework-aligned family (for example Microsoft.Extensions.* with the runtime) as one unit.
4. Skip any target version published less than 7 days ago; pick the newest eligible version instead and list the skipped ones.
5. Record the `bot-pr-lifecycle` baseline for each affected area; Docker-dependent test failures count as environmental, not regressions.

Complete when every candidate has an ecosystem, current version, target version, and class, and a baseline exists.

## 3. PR 1: minor and patch (auto-complete)

1. Apply all minor and patch bumps, editing the same place the repo declares versions (central props, inline `.csproj`, `package.json` plus lockfile via the package manager). Preserve formatting.
2. Build, run the repo's lint or format check, and run tests for every touched area. A failure that also fails on the baseline is pre-existing: note it, do not chase it. A new failure means narrow the bump: revert the offending package to its previous version, list it as deferred with the error, and continue.
3. Commit with the repo's convention (default `chore(deps): minor and patch dependency updates`), listing each `name old -> new`.
4. Open the PR and enable auto-complete as `bot-pr-lifecycle` section 3 describes (auto-complete is allowed for this PR). The description lists bumped packages, skipped and deferred ones with reasons, blocked ecosystems, check results, and the pre-existing failures.
5. Track it with `bot-pr-lifecycle` section 4.

Complete when the PR is open, auto-complete is confirmed set, and the build and tests match or beat the baseline. If no minor or patch updates exist, skip this section and say so.

## 4. PRs 2..n: majors (ask first, no auto-complete)

1. Group majors into the smallest sensible PRs: one per framework family or tightly coupled set, otherwise one per package. Present the groups (package, current to target, known breaking-change risk) and ask the human which to proceed with. Stop and do nothing further on majors until they answer; migrate only the approved groups. If no answer can be obtained, skip to section 5 and list the groups as pending approval. If no majors exist, skip this section.
2. Create a fresh worktree per group under `bot-pr-lifecycle` section 2, branched from the default branch (not from PR 1), unless the group needs PR 1's bumps; then branch from PR 1's branch and say so in the PR. The several PRs in this run are intended output; `bot-pr-lifecycle` section 1's active-PR check applies to earlier runs only.
3. Read the release notes or migration guide for each package (web search or the package's changelog) and list breaking changes that touch this repo's code.
4. Bump the version, migrate the code to compile, pass lint, and pass tests, and update affected docs and `AGENTS.md` build notes. Keep the migration in the same PR as its bump.
5. Run the same build, lint, and test gate as section 3. If migration cannot be completed cleanly, open the PR as a draft, explain the blocker, and do not push half-working code to a ready PR.
6. Open and track the PR with `bot-pr-lifecycle` sections 3 and 4, auto-complete off. The description lists breaking changes found, code changes made, risks, and rollback (revert the PR). Request review from the human who invoked this skill when the host supports it.

Complete when every approved major group has a PR or a stated blocker, declined or unanswered groups are listed untouched, and none has auto-complete set.

## 5. Report

Return a table: PR link, scope, auto-complete state (on or off), check results. Then list skipped (younger than 7 days), deferred (regressions), blocked (feed auth), and pre-existing failures. Remind the human which major PRs await their review.

Complete when the table and all four lists are returned, with "none" stated for empty lists.

## Boundaries

- Lockfile-only churn from a package manager is acceptable; hand-editing a lockfile is not.
- Do not widen version ranges, add dependencies, or remove audit suppressions or security settings to get green.
- Remove the worktree only when the human asks.
