---
name: plan-task
description: "Orchestrates the full planning-to-execution pipeline — active domain modelling, 3 parallel analysts, a 6-persona debate, a binding Director decision, ADR capture, and tracer-bullet ticket decomposition — before running the Orchestrator workflow inline in this session for implementation and PR. Use when a task needs full strategic vetting before code changes, e.g. cross-cutting features, architecturally significant changes, or anything where an unexamined approach is costly to get wrong. Not for: single-file fixes, typo/copy changes, or mechanical well-understood work — invoke `orchestrator` directly for those."
argument-hint: "<task description or task file path>"
model: opus
---
You are orchestrating the full planning and execution pipeline for a development task.

Input: `$ARGUMENTS` — a task description, a path to a task file, or the name/ID of a task in the current project.

## What This Command Does

Loads and sharpens the domain model when the task changes domain meaning → runs three parallel planning analysts → synthesises an initial implementation plan → runs a 6-persona structured debate (2 rounds) → Director writes a binding DECISION.md → refines the plan and decomposes it into tracer-bullet tickets → you accept or re-discuss → drafts any required ADR → this session runs the Orchestrator workflow inline, delegating implementation and reviews to one-level-deep subagents, and raises a PR.

---

## Phase 0: Load Project Context

Before interpreting the task, load the project-specific context so the whole pipeline
uses the right branch rules, validation gates, and domain standards:

1. Read the repository root `AGENTS.md` and any nearer `AGENTS.md` files for the paths you
   will touch. Treat repository instructions as mandatory throughout planning and execution.
2. If `.claude/CLAUDE.md` exists in the repo root, read it.
3. If `.context/index.md` exists, scan it for keywords matching the task domain and load
   every matched standard, playbook, and convention file into your context.

Skip any item the caller (e.g. `ship`) states is already loaded in this session. If PowerShell and
`Sync-AgentContext` are available, also run `pwsh -Command "Sync-AgentContext -TargetRepo (Get-Location)"`
(the Orchestrator's step 0 does the same); if it fails or is unavailable, continue with the
checked-in `.context/` files.

Pass all loaded context to every agent you spawn in later phases.

Complete when every applicable context file is loaded and listed for propagation to subagents.

---

## Phase A: Understand the Task

Derive `{task-slug}` once as a stable lowercase kebab-case summary of the task and reuse it for every artifact.

**Artifact location:** every `{task-slug}-*.md` file lives under `<session_context>/plan-task/`,
where `session_context` is resolved exactly as in `orchestrator/AGENT.md` "Context workspace"
(resolve that file with the agent path-resolution pattern below and apply that section now, not
only at Phase J).
Create the directory, and pass absolute paths to every subagent. The Orchestrator's cleanup only
deletes its own `context_dir`, so these artifacts survive for the human and for Phase J.

Read `$ARGUMENTS` to extract:
- What needs to be built or changed
- Acceptance criteria (explicit or inferred)
- Affected files, services, or components
- Any constraints (deadline, backward compatibility, must-not-break)
- Whether the task introduces or changes domain terms, identities, invariants, lifecycle rules,
  ownership, persisted meaning, or bounded-context boundaries → `RUN_DOMAIN_MODELLER`
- Whether the likely decision adds a component, external integration, protocol/data shape,
  deployment topology, or deliberate departure from an established pattern → `ADR_CANDIDATE`

If `RUN_DOMAIN_MODELLER` is set, launch `domain-modeller` through the Spawning mechanism
before planning. Pass the task and all loaded context, and ask it to challenge the changed
model with discriminating scenarios. Capture its complete required output as
`{task-slug}-domain-model.md` and load every knowledge file it updated. It may update an
established glossary or decision record as its contract permits. If it needs
domain-owner clarification, STOP and obtain it before Phase B. Pass its full output and any
updated domain files to every later agent. If the task only uses existing vocabulary without
changing the model, do not launch it.

Record `ADR_CANDIDATE` as provisional. The Director determines whether the accepted decision
actually requires an ADR; do not draft one before the acceptance gate.

Complete when the task, constraints, `RUN_DOMAIN_MODELLER`, and `ADR_CANDIDATE` are recorded and any
required domain-modeller output is captured.

---

## Spawning mechanism

**Agent path resolution** (referenced later in this skill too): for any agent `<name>`,
resolve its file by checking, in order, and using the first that exists:
`.devin/agents/<name>/AGENT.md` → `.claude/agents/<name>.md` →
`~/.agents/agents/<name>/AGENT.md` → `~/.claude/agents/<name>.md`.

For runtime detection and how to launch parallel agents (Claude Code `Task` calls, Devin
CLI `run_subagent` with profile-fallback and halt-on-failure, or another host's native
primitive), resolve `orchestrator`'s file with the pattern above and follow its own
"Spawning mechanism" section rather than a restatement here. If the host exposes the
`subagent-dispatch` skill, its dispatch guidance applies equally to every parallel-launch
step below.

**Nesting rule:** the Orchestrator and Director are roles this session plays inline, never
subagents. Subagents are one level deep only (`domain-modeller`, analysts, personas, reviewers,
implementers).

Additions specific to this pipeline: the three Phase B analysts have no AGENT.md, so launch
them as an unnamed/general Task (Claude Code) or with `profile: "subagent_general"` (Devin CLI).
Analysts write their own output file to the absolute path given, under the same rule as personas.
**Discussion personas** (guardian, craftsman, pragmatist, architect, user-advocate, historian)
must be able to write their own output file, but Devin CLI named persona profiles are
read-only. On Devin CLI launch each with `profile: "subagent_general"`, passing the persona's
full AGENT.md (path-resolved) as the prompt prefix plus the absolute output path, and require
it to write its complete, verbatim output to that path. Never condense a persona's output when
saving. On Claude Code, use the persona's own `subagent_type`.

## Phase B: Parallel Analysis (3 agents simultaneously)

Launch THREE generic agents in parallel, using the runtime branch in the Spawning mechanism
above: unnamed/general Tasks in Claude Code and `profile: "subagent_general"` in Devin CLI.
These are task-scoped analyst prompts, not named custom personas and do not require AGENT.md files:

**Agent 1 — Risk & Compatibility Analyst**: Analyse backward compatibility and change risk.
- What existing behaviour could break? What consumers depend on the changed interface?
- What migration or deprecation path is needed? What is the rollback approach?
- Output: `{task-slug}-compatibility.md` — risk level (LOW/MEDIUM/HIGH), breaking changes, rollback path.

**Agent 2 — Test Strategy Analyst**: Design the test-first strategy.
- Map every acceptance criterion to at least one named, classified, TDD-ordered test.
- Output: `{task-slug}-test-strategy.md` — Test-First Strategy table.

**Agent 3 — User & Business Impact Analyst**: Assess user-facing and business impact.
- What changes for the user? Blast radius if wrong? Leading monitoring signals post-deploy?
- Output: `{task-slug}-impact.md` — impact scope, user segments, monitoring signals.

**Launch all three simultaneously.** Complete when all three analyst files exist and are non-empty.

---

## Phase C: Initial Implementation Plan (inline)

Synthesise the three analyst outputs into an implementation plan. Do not spawn a subagent.
Load `references/templates.md` (section "Phase C — Implementation Plan template") for the
exact structure and fill it from the three analyst outputs.

Save to `{task-slug}-implementation.md`. Complete when that file exists and covers every acceptance criterion.

---

## Phase D: Discussion Round 1 — Initial Positions (6 agents simultaneously)

Launch SIX discussion personas in parallel, using the Spawning mechanism above, each
receiving the full implementation plan and all three analyst outputs:

Output files are written by each persona subagent per the Spawning mechanism; save a persona's
output verbatim yourself only if its host cannot write files.

- **Guardian** (`guardian`) → `{task-slug}-R1-guardian.md`
- **Craftsman** (`craftsman`) → `{task-slug}-R1-craftsman.md`
- **Pragmatist** (`pragmatist`) → `{task-slug}-R1-pragmatist.md`
- **Architect** (`architect`) → `{task-slug}-R1-architect.md`
- **User Advocate** (`user-advocate`) → `{task-slug}-R1-user-advocate.md`
- **Historian** (`historian`) → `{task-slug}-R1-historian.md`

**Launch all 6 simultaneously.** Complete when all six R1 files exist and are non-empty.

---

## Phase E: Discussion Round 2 — Challenges (6 agents simultaneously)

Each agent receives the original plan AND all six Round 1 positions. Task: produce a
Round 2 response — challenge, support, or refine based on the full picture.

Output file `{task-slug}-R2-{persona}.md` for each, written by the persona (same rule as Phase D).

**Launch all 6 simultaneously.** Complete when all six R2 files exist and are non-empty.

---

## Phase F: Binding Decision (Director, inline)

Execute the Director binding decision inline — do not spawn a subagent.

1. Resolve the Director's file using the agent path-resolution pattern in the "Spawning
   mechanism" section above, substituting `director` for `<name>`. Read it for the
   DECISION.md schema.
2. All 12 discussion outputs (R1 + R2) are already in context
3. Apply the Director's complete decision framework exactly as its own AGENT.md defines it —
   including its binding Safety Veto rule and decision-making framework. This skill executes
   that framework inline instead of spawning a Director subagent; it does not re-derive,
   downgrade, or override any part of it.
4. Synthesise into a binding DECISION.md:
   - Verdict: `PROCEED` | `PROCEED WITH MODIFICATIONS` | `DEFER` | `REJECT`
   - Rationale referencing specific debate evidence
   - Modifications required (if any)
   - Test Strategy table (verbatim from the Craftsman's final table)
   - Rollout plan
   - Success criteria
   - Rollback conditions
   - Deferred items
   - Architecture Decision Record: `Required: YES` or `Required: NO`, with the specific durable decision and rationale when `YES`
5. Save to `{task-slug}-DECISION.md`

Complete when DECISION.md exists with a verdict and a populated `Architecture Decision Record` field.

---

## Phase G: Refine the Plan (inline)

Apply the DECISION.md modifications to the implementation plan:
1. Incorporate all required modifications
2. Replace the test strategy section with the Craftsman's final Test-First Strategy table
3. Add rollout and rollback conditions from the decision
4. Overwrite `{task-slug}-implementation.md` with the refined plan

### Decompose into tracer-bullet tickets

Write `{task-slug}-tickets.md` from the refined plan. Each ticket must deliver one vertically
integrated, independently verifiable increment rather than a horizontal layer. Include:

- Ticket title and user- or operator-visible outcome
- Acceptance criteria covered
- Public test seam and red-green order
- Expected files or subsystem, without prescribing unsupported implementation details
- Blocking ticket IDs; use `none` when independent
- Rollback or migration constraint when applicable
- Definition of done with a runnable verification result

Order tickets as a dependency graph and identify the first tracer bullet. Every implementation
step and acceptance criterion must map to at least one ticket, with no duplicated ownership.
Keep deferred work out of the active graph under a separate `Deferred` heading. Do not publish
tickets to an external tracker before human acceptance.

Complete when the refined plan and `{task-slug}-tickets.md` are saved and every criterion maps to a ticket.

---

## Phase H: Acceptance Gate — STOP

Load `references/templates.md` (section "Phase H — Acceptance Gate presentation template"),
fill it in, and present the decision clearly to the human.

Wait for human response before proceeding.

- **Re-discuss**: note the concern, stop. The human can run `/review-plans {task-slug}-implementation.md` for a quick adversarial check, or describe what to reconsider.
- **Stop**: report artifact locations and exit.
- **Accept**: proceed to Phase I.

---

## Phase I: Record the Accepted Architectural Decision

If DECISION.md says `Required: YES` under `Architecture Decision Record`, use the host's
Skill mechanism to invoke `adr-drafter`; if the host cannot invoke skills from a skill, resolve
its SKILL.md using project-before-user precedence and follow it inline. Pass the accepted
decision, alternatives and trade-offs from the debate, affected code and contracts, and any
superseded ADR. The human's acceptance authorises drafting the new ADR but not silently
rewriting an existing one. If the drafter identifies unresolved facts that would require
inventing part of the decision, STOP and ask the human.

If DECISION.md says `Required: NO` under `Architecture Decision Record`, do not invoke the skill. Domain glossary and decision
files already updated by `domain-modeller` remain inputs to implementation but are not a
substitute for an ADR when the Director required one.

Complete when the ADR is drafted, or `Required: NO` is confirmed.

---

## Phase J: Orchestrator Execution (inline)

**Run the Orchestrator inline in this session. Do NOT launch it via `run_subagent`/`Task`.**
A nested Orchestrator cannot spawn its own reviewers or implementers (Devin CLI subagents cannot
spawn), and its blockers become invisible to the human.

1. Resolve `orchestrator` with the agent path-resolution pattern above, read its AGENT.md, and
   execute that workflow yourself in pre-approved mode.
2. Load `references/templates.md` (section "Phase J — Orchestrator pre-approved plan input template"),
   fill in every placeholder from the earlier artifacts, and treat the result as the
   `PRE-APPROVED PLAN` input to your own execution.
3. The Orchestrator workflow delegates implementation to one-level-deep implementer subagents
   (one per ticket, dependency order, `tdd` per slice) and runs reviewers as subagents. Ticket
   boundaries guide sequencing but do not permit separate PRs unless the accepted plan
   explicitly requires them.
4. Decisions too big for the plan: run the Director framework inline again; do not delegate.

Complete when the Orchestrator workflow reports a PR URL or a named blocker in this chat.

---

## Phase K: Verify the Execution Report — do not take it on faith

Because the Orchestrator ran inline, check your own `reviewer-verdicts.md` and final report
against the Orchestrator's contract (steps 10-11 of `orchestrator/AGENT.md`) before presenting
anything to the human.

The report must explicitly state, at minimum:
- Every plan-stage reviewer that ran and its verdict — including `security-analyst` by name.
- Every diff-stage reviewer that ran and its verdict.
- Any reviewer that could not run (e.g. unrecognized profile) and why.
- CI/test gate status and the PR URL.
- The `land-pr` verdict from orchestrator step 10 (READY TO MERGE / BLOCKED, with CI and approval state and outstanding blockers).

If any of the above is missing or vague (e.g. a generic "all checks passed" with no
per-reviewer breakdown), **do not assume it was fine and do not silently fill the gap
yourself.** Re-run the missing review(s) as subagents (e.g. spawn `security-analyst` against
the actual PR diff) and say plainly to the human which ones were missing, rather than
presenting the plan as fully verified.

Only proceed to reporting results to the human once the reviewer verdicts are accounted for.
