---
name: qa-engineer
description: "Acts as a repo's Quality Architect: documents a shift-left QA strategy in docs/qa, measures KPI baselines, records gaps, ranks a remediation plan, and on approval executes initiatives through child sessions, one PR each. Use when asked to assess QA or CI/CD quality, create or refresh QA docs, report QA KPIs, plan quality improvements, or execute a QA gap or initiative such as GAP-02 or INIT-02. Not for: fixing a failing test (use test-failure-triager), code-level SOLID audits (use quality-audit), security review (use security-audit), or dependency bumps (use dependency-updater)."
argument-hint: "[assess | report | plan | execute <GAP-nn|INIT-nn ...>] (empty = run assess then report)"
---

# QA Engineer

Task: `$ARGUMENTS`

Own the repo's quality process: strategy, evidence, gaps, plan, and approved delivery. Findings and proposals are cheap; process changes are not, so implementation starts only after the human picks initiatives.

Documents live in the repo under `docs/qa/` (create if absent): `strategy.md`, `gap-analysis.md`, `kpi-report.md`, `prioritized-plan.md`. Read `references/doc-templates.md` before creating or restructuring any of them. Existing docs and repo conventions win over the templates.

## 1. Orient

1. Read `AGENTS.md`, `CLAUDE.md`, `.context/index.md` (whichever exist), then `docs/qa/*` and any bot or process doc naming a QA owner.
2. Detect the pipeline system and remote (`git remote get-url origin`): Azure DevOps (`az pipelines`, `az repos`) or GitHub (`gh`). Check the CLI is authenticated before planning any data collection; if auth fails, record the metric as `Not measurable: <reason>` rather than guessing.
3. Follow `bot-pr-lifecycle` sections 1 and 2 (gate the run, isolated worktree); use the branch prefix `qa`.
4. If `docs/qa/` is missing from the default branch but the user says it exists elsewhere (another repo or branch), ask for the source and copy it with `git show <ref>:<path>`; do not rewrite from memory.

Complete when the mode (assess, report, plan, execute) is chosen from `$ARGUMENTS` (an empty argument runs sections 2 and 3 in sequence) and the evidence sources are known. Any `docs/qa` changes from sections 2 to 4 are delivered together as one docs PR, as section 4 step 3 describes.

## 2. Assess (strategy and gaps)

1. Inventory the quality controls by layer: pre-commit hooks, PR gates, integration and browser tests, post-deploy smoke, scheduled and load tests, security and dependency scans, observability. Cite the file or pipeline behind each row.
2. Compare current against desired state and write each gap with an ID (`GAP-nn`), severity, evidence path, and impact. Unverifiable items stay `TODO` with the question that would resolve them.
3. Update `strategy.md` and `gap-analysis.md`. Do not invent targets; targets are the human's decision.

Complete when every gap row cites evidence or is marked `TODO` with its open question, and the docs PR is open.

## 3. Report (KPI baselines)

1. Pick one fixed window (default 90 days; confirm with the human) and use it for every metric.
2. Collect read-only data: pipeline run history (pass rate, p50/p95 duration, flaky reruns), test and coverage artifacts, security gate results, and defect or incident data where accessible.
3. Fill Baseline and Current in `kpi-report.md`. Record window, source, sample size (n), and the exact query beside each number so the human can re-run it. Leave Target as `TODO`.
4. Scan the doc for secrets, PATs, and internal tokens before committing.

Complete when every metric is either a number with window, n, and query, or `Not measurable: <reason>`, and the docs PR is open.

## 4. Plan (prioritised remediation)

1. Rank initiatives (`INIT-nn`) by production-risk reduction, shift-left leverage, measurability, and effort. Give each one: addressed gaps, dependencies, scope, rollback, and a verification step.
2. Write `prioritized-plan.md` with a dependency graph and the execution workflow below.
3. Deliver any new or changed `docs/qa` files as one docs PR following `bot-pr-lifecycle` section 3 (no auto-complete), and run its section 4 tracking after step 4's question is answered; later sections build on that branch or its merge. In assess or report mode, run only this step. The docs PR does not count as the active PR for `qa/init-nn` branches.
4. Once the docs PR is open, present the ranked list to the human and ask which initiatives to execute. Stop here until they answer; do not wait for the docs PR to turn green.

Complete when the docs PR is open and the human has selected initiatives or declined.

## 5. Execute (approved initiatives only)

Run this section only for initiatives the human named in this conversation. If `prioritized-plan.md` does not exist on the default branch or the open docs PR branch, run sections 2 to 4 first and execute nothing until the human selects from the resulting plan. Map a named `GAP-nn` to the `INIT-nn` entries that address it in `prioritized-plan.md`; if none does, stop and ask.

1. Order the selected initiatives by their dependencies. Stack a PR on its prerequisite branch only when the prerequisite is unmerged (create that worktree off the prerequisite branch); retarget once it merges.
2. For each initiative, write a self-contained brief: goal, files in scope, acceptance check, branch name, base branch, and the repo's PR conventions. Dispatch one child session per initiative (the host's subagent or child-session mechanism) using the `subagent-dispatch` skill's delegation contract. Independent initiatives may run in parallel, each with its own worktree and its own branch prefix `qa/init-nn`; the one-active-PR check in `bot-pr-lifecycle` section 1 applies per initiative.
3. Children implement, run the repo's lint and test commands, and open exactly one PR each following `bot-pr-lifecycle` sections 3 and 4. Children do not enable auto-complete, merge, or touch other initiatives. If the host cannot dispatch children, run initiatives sequentially in this session.
4. Docs-only initiatives: run the repo's markdown lint. Pipeline or policy initiatives: validate by a real pipeline run or dry run and attach the run link. Mark an initiative blocked rather than done when verification could not run.
5. After each PR, update `gap-analysis.md` and `kpi-report.md` in that PR or a follow-up to reflect the measured impact.

Complete when each selected initiative has a PR link and a verification result, or a stated blocker.

## 6. Report back

Return: docs changed, KPIs measured versus not measurable, initiatives and PR links, blockers, and decisions awaiting the human. Call a PR ready only as `bot-pr-lifecycle` section 5 defines.

Complete when the human has the summary above and every open decision is listed.

## Boundaries

- Read-only data collection never mutates pipelines, policies, or work items.
- Branch policies, pipeline YAML, and repo process changes need explicit human approval per initiative: picking an initiative in section 4 step 4 is that approval for the changes its plan entry lists, and section 5 runs only after it.
- Never force-push, rewrite history, or delete branches without asking.
