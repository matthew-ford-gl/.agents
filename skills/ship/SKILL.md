---
name: ship
description: "Routes and delivers a task end-to-end through the proportionate planning path, specialist review gates, implementation, validation, and a PR. Use when the user asks to ship, implement, or deliver a one-shot change and wants one plan-approval checkpoint before autonomous execution. Not for: per-route UI iteration loops (use iterate), planning without implementation (use plan-task), or an existing PR (use land-pr)."
argument-hint: "<task to ship>"
model: sonnet # routing and one-shot orchestration need reliable multi-step tool use; strategic work is delegated to plan-task's stronger model
---
# Ship

Task: `$ARGUMENTS`

Use one front door and select the planning depth from repository evidence. The human approves the
selected plan once. Planning ends at that gate; execution runs in a new session (section 4) that
owns ordinary technical corrections and returns only for decisions that change the accepted
mandate.

## 1. Load enough context to route

1. Read the repository root `AGENTS.md` and any nearer `AGENTS.md` files for likely affected paths.
2. Read repository `.claude/CLAUDE.md` when present.
3. Scan `.context/index.md` when present and load matching project guidance.
4. Inspect the task's likely code boundaries, contracts, persistence, deployment units, and recent
   history using directory listings, targeted greps, and git status/log. Keep this shallow: do not
   read ADRs, whole modules, or full entities merely to classify the route. Delegated agents read
   those themselves, and anything read here is re-sent on every later turn of this session.
5. When the task spans several repositories or applies one config, rule, or script across them,
   inspect each target repo's real layout (pipeline files, triggers, existing config) before
   designing the shared solution. Do not assume the targets share one structure.

Complete when the likely scope and every strategic-routing condition below have an evidence-backed
true or false result.

## 2. Select one planning route

Choose **STRATEGIC** when any condition is true:

- the task changes architectural boundaries, component ownership, or dependencies between
  deployable units;
- it changes a public API, protocol, persisted-data meaning, migration order, or rollout topology;
- it introduces or changes domain identities, invariants, lifecycle rules, or bounded contexts;
- multiple materially different approaches remain and their trade-offs affect users, operations,
  compatibility, or rollback;
- failure has a high blast radius or no straightforward rollback;
- repository instructions explicitly require an ADR or strategic review for this change.

Choose **DIRECT** otherwise. File count alone does not make a task strategic. If evidence is
insufficient to classify one of the conditions, ask one focused question rather than defaulting to
the expensive route.

State the route and one-line evidence. Complete when exactly one route is selected.

## 3. Dispatch the selected workflow

For **STRATEGIC**, resolve `plan-task` using project-before-user precedence:
`.devin/skills/plan-task/SKILL.md` → `.claude/skills/plan-task/SKILL.md` →
`~/.agents/skills/plan-task/SKILL.md` → `~/.claude/skills/plan-task/SKILL.md`. Invoke it through the
host skill mechanism when available; otherwise read and follow the resolved file. Pass `$ARGUMENTS`
and the routing evidence. `plan-task` owns strategic debate and the human acceptance gate. Under
`ship`, it stops at that gate and hands off per section 4 instead of running its Phase J in this
session. Do not run a second plan or Orchestrator invocation in the planning session.
When `plan-task` is followed inline rather than invoked as a skill, the debate runs at this
session's model, not `plan-task`'s configured model, so prefer skill invocation when the host supports it.

For **DIRECT**, resolve Orchestrator using project-before-user precedence:
`.devin/agents/orchestrator/AGENT.md` → `.claude/agents/orchestrator.md` →
`~/.agents/agents/orchestrator/AGENT.md` → `~/.claude/agents/orchestrator.md`. Read it and execute
that workflow with `$ARGUMENTS` and the loaded project context. Orchestrator owns the plan approval
gate; execution follows in a new session per section 4.

**Nesting rule (all routes):** The parent is a thin coordinator. Orchestrator and `plan-task`
phases run in the parent, but all heavy work is a child: `domain-modeller`, Phase B analysts,
discussion personas, reviewers, per-ticket implementers, long-running commands, and
`pr-fixer`/`code-reviewer` inside `land-pr`. Children never spawn. Never launch the Orchestrator
via `run_subagent`/`Task`. Any blocker is reported in this chat.

If a workflow file resolves in none of the listed locations, report the missing workflow and stop
rather than improvising the pipeline.

For every delegated agent, use the same project-before-user path precedence and pass pointers to
loaded context rather than duplicating verbose content. Tell the chosen workflow that step 1's
`AGENTS.md`, `.claude/CLAUDE.md`, and `.context/index.md` items are already loaded, so it need not
re-read them.

Complete when the planning session has written `execution-state.md` after the human accepted the
plan, or reports a precise human-decision, safety, permission, or external blocker.

## 4. Parent context contract and execution handoff (all routes)

The parent holds only paths, verdicts, and a state file, because everything it reads is re-sent on
every later turn. The work directory is `plan-task`'s `context_dir` on STRATEGIC, otherwise
`.ship/<task-slug>/`.

1. **Handoff.** On both routes, the planning session ends at the human plan-approval gate with all
   artifacts on disk. Write `execution-state.md` (plan path, ticket list, status per ticket) in the
   work directory, tell the user to start execution from it, and stop. Execution is a new session
   that starts from that file and owns the PR.
2. **Budget.** Children write full output to files in the work directory and return at most
   10 lines: the file path plus a `VERDICT:` line. The parent reads only the first line
   (`VERDICT:`) of a verdict file, never a full report. Put this cap in every child brief.
3. **Banned reads.** Beyond the Phase 1 repo context, the parent does not read source files,
   agent definition files (`AGENT.md`, including the Director's), analyst files, ADRs, or large
   instruction files. Pass paths to children.
4. **Execution loop.** One child per ticket, driven by `execution-state.md`. Per ticket the
   parent dispatches the child, verifies with one command, appends at most 3 lines to the state
   file (ticket, result, commit/path), and drops everything else. Reviewers are separate children
   that write verdict files.
5. **Director.** A child synthesises a digest of at most 40 lines of the debate round 1 and
   round 2 positions; the parent reads only that digest as the Director's input.
6. **Long-running work.** Any command expected to exceed 10 minutes (full backend test run,
   restore wait, large build) runs in a child, never the parent. The child returns pass/fail,
   the log path, and the failing test names only.

Complete when the execution session reports its PR or a precise human-decision, safety,
permission, or external blocker.
