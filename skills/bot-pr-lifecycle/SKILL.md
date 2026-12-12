---
name: bot-pr-lifecycle
description: "Defines the shared operating rules for autonomous maintenance-bot skills: isolated worktree, one active PR at a time, fresh small worker sessions, tracking each PR to green, bounded rework, and when a PR may be called ready. Loaded by qa-engineer, dependency-updater, dead-code-remover, performance-fixer, telemetry-auditor, docs-drift-fixer, and security-fixer rather than invoked directly. Use when a skill says to follow bot-pr-lifecycle, or when running any recurring or batch-style repo maintenance that ends in pull requests. Not for: one-off feature delivery (use ship), reviewing someone else's PR (use review-pr), or replying to review threads alone (use ado-pr-actions)."
argument-hint: "[PR id or url to track] (empty = rules only)"
user-invocable: false
---

# Bot PR lifecycle

Task: `$ARGUMENTS`

Shared rules for maintenance skills that open PRs. The calling skill decides what the change is and whether auto-complete is allowed; this skill decides how the PR is made, tracked, and handed over.

## 1. Gate the run

1. Read `AGENTS.md`, `CLAUDE.md`, and any bot or process doc (for example `docs/bots/README.md`) for conventions, schedules, and pause state.
2. A run is on-demand when the user invoked the calling skill in this conversation; proceed. A scheduled or recurring run stops with a one-line note if the repo documents recurring bot work as paused.
3. Use the branch prefix the calling skill declares (default `bot/<calling-skill>`). List open PRs under it. If one is active from an earlier run, continue it instead of opening another. Within one run, open a second PR in parallel only when its components and the PR build policies' path filters do not overlap the first; otherwise queue it. A calling skill may tighten this to strictly one open PR, or state that it plans several PRs per run (and how it sequences or stacks them); its rule wins over this default.

Complete when the run is allowed and there is no conflicting active PR, or the run was stopped with a note.

## 2. Isolate the work

1. Fetch the default branch and create a worktree off it without tracking, so a plain push can never target the default branch: `git fetch origin <default> && git worktree add --no-track -b <prefix>/<topic>-<yyyymmdd> ../<repo>.worktrees/<name> origin/<default>`. Reuse the repo's worktree naming when one exists. When the calling skill stacks a dependent PR, use the prerequisite branch in place of `origin/<default>`.
2. Do each PR's implementation, and each rework round, in a fresh small worker session with a self-contained brief (goal, files in scope, acceptance check, branch, base, PR conventions), following the `subagent-dispatch` skill. If the host cannot dispatch sessions, work inline but keep the change set small.
3. Record a baseline before changing anything: build, lint, and tests on the untouched branch. Failures already present on the baseline are pre-existing; report them and do not chase them.

Complete when the worktree is clean, tracks nothing, and the baseline is recorded.

## 3. Open the PR

1. Commit with the repo's convention and plain-push the branch (`git push -u origin <branch>`); never force-push.
2. Open the PR: Azure DevOps via `create-ado-pr`, GitHub via `gh pr create`. The description states what changed, why, evidence, checks run, pre-existing failures, and what is deliberately out of scope.
3. Enable auto-complete only when the calling skill explicitly allows it. Azure DevOps: `az repos pr update --id <id> --auto-complete true --squash true --delete-source-branch true`; GitHub: `gh pr merge --auto --squash --delete-branch`. Query the target branch's policies first and warn if none gate the merge.

Complete when the PR URL is recorded and auto-complete matches what the calling skill allows.

## 4. Track to green

Poll every 5 minutes for at most 12 rounds per PR, then report its state as pending and stop. Each round, check:

- **Builds and policies:** `az repos pr policy list --id <id>` and `az pipelines runs list` (Azure DevOps), or `gh pr checks <n>` (GitHub). Read the failing log, fix the cause in the PR's scope, and push.
- **Conflicts:** use `merge-default-branch` to merge the default branch in; use `resolving-merge-conflicts` for conflicts.
- **Review threads:** list and reply with `ado-pr-actions` (Azure DevOps) or `gh pr view <n> --comments` and `gh api` review-comment endpoints (GitHub). Apply requested changes inside the PR's scope, reply, and resolve only threads the change fully addresses. Surface scope-expanding requests to the human.
- **Staleness (when continuing an earlier run's PR):** a PR with no activity for 3 days gets a status note to the human, not silent abandonment.

Allow at most 3 rework rounds per PR. After that, stop and report the blocker with evidence. A failure caused by the base branch or the environment is reported, not fixed in this PR.

Complete when the PR is green and conflict-free, the blocker is reported, or the 12-round poll limit is reached and the PR is reported as pending.

## 5. Hand over

Call a PR ready only when every build and blocking policy is green, it is conflict-free, and no unresolved thread remains. Never approve your own PR, merge it (other than via the auto-complete the calling skill allowed), or remove the worktree unprompted. Report per PR: link, state, auto-complete on or off, checks, open threads, and next action for the human.

Complete when each PR is reported as ready, blocked, or pending (poll limit reached), with its reason.
