# plan-task Templates

Exact templates for `plan-task` phases that produce structured artifacts. SKILL.md tells you
when to load each section below — load only the one you need for the phase you are on.

## Phase C — Implementation Plan template

```markdown
# Implementation Plan — {task name}

## Summary
{2–3 sentences on what this change does and why}

## Approach
{Step-by-step implementation sequence}

## Test-First Order
{Reproduce the Test Strategy Analyst's table here verbatim}

## Risks
{Top 3 risks and mitigations from the Risk Analyst}

## Monitoring
{Post-deploy signals from the Impact Analyst}

## Decision Records
{Whether this is an ADR candidate, the decision that may need recording, and why; otherwise `None`}
```

## Phase H — Acceptance Gate presentation template

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PLANNING COMPLETE — {task name}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Verdict: {PROCEED | PROCEED WITH MODIFICATIONS | DEFER | REJECT}

{If PROCEED WITH MODIFICATIONS, list each modification as a bullet}

Key risks identified:
  {2–3 most significant risks from the debate}

Test strategy: {n} tests across {layers} — see {task-slug}-DECISION.md for full table
Tickets: {n} tracer-bullet tickets — see {task-slug}-tickets.md
ADR: {required and decision summary (drafted after acceptance) | not required}
Panel: {personas run and why}; Round 2: {run for X | skipped, why}
Cost so far: {n} subagents run; parent context ~{k}k tokens

Deferred: {anything explicitly out of scope}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Options:
  [A] Accept — continue into the Orchestrator workflow (inline) to implement and raise a PR
      (when invoked from `ship`: write execution-state.md and stop; execution is a new session)
      (staged plan: say which stages, e.g. "A stage 1" or "A all")
  [R] Re-discuss — describe what you want reconsidered
  [S] Stop here — take the plan and implement separately
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

## Phase J — Orchestrator pre-approved plan input template

Self-brief for the inline Orchestrator run; fill it in and use it as the plan input. Do not send
it to a separate agent.

```
PRE-APPROVED PLAN — skip step 3 and the human approval STOP.

The following plan has been through a full persona debate and has been accepted by the
human. Treat it as the output of Orchestrator step 3. Resume the workflow at step 4 (fan out
plan-stage reviewers) and proceed through to PR.

PROJECT CONTEXT: AGENTS.md, .claude/CLAUDE.md, and matched .context/ files were already loaded
and `Sync-AgentContext` was handled by plan-task Phase 0 — skip the step 0 and step 2 reloads.

TASK:
{original $ARGUMENTS}

ARTIFACTS (absolute paths; read each section only when the step needs it, do not paste contents):
- Refined plan: {task-slug}-implementation.md
- Binding decision: {task-slug}-DECISION.md
- Analysts: {task-slug}-compatibility.md, -test-strategy.md, -impact.md
- Tickets: {task-slug}-tickets.md (with PR/stage per ticket)
- ACCEPTED SCOPE: {single PR | stages accepted}; follow the Orchestrator's "Multi-PR (staged) plans" section when staged
- Domain model: {task-slug}-domain-model.md and updated files, or `No active model change`
- ADR: {new ADR path, or `Not required`}
```
