---
name: subagent-dispatch
description: >-
  Guides whether and how to dispatch subagents with run_subagent — whether
  to delegate or work inline, the four-part delegation contract, model and
  effort selection, parallel fan-out sizing, and dispatching independent
  verifier agents. Use before any run_subagent call: spawning subagents,
  fanning out work across files or research angles, delegating exploration
  or review, briefing a verifier, or deciding whether delegation is worth it
  at all. Not for: wording a prompt that isn't an agent dispatch (use
  prompt-craft) or authoring reusable skill and agent definition files —
  structure, frontmatter, and evals (use skill-creator); their prompt bodies
  (use prompt-craft).
when_to_use: >-
  Before calling run_subagent. Trigger phrases: dispatch an agent, spawn a
  subagent, use subagents, fan out, parallelize with agents, delegate this
  search, research, or review, have an agent verify, run agents in parallel.
model: sonnet
---

# Dispatching subagents

Guidance for writing `run_subagent` calls. A subagent is a context-isolation tool: it spends tokens in its own window and returns a distilled summary, so your window stays clean. That isolation is also the failure surface — the delegation prompt is the only channel in, and the return summary is the only channel out. Keep both channels precise.

Platform mechanics: `references/mechanics.md` in this skill directory · Orchestration patterns: `references/patterns.md` in this skill directory · Verifier dispatch: `references/verifier-dispatch.md` in this skill directory

## Tools

| Concept | Devin CLI |
|---|---|
| Spawn work | `run_subagent` (`title`, `task`, `profile`, `is_background`, optional `resume`) |
| Wait or follow up | `read_subagent` (`agent_id`, `block`, `timeout`); `resume` on `run_subagent` sends a new prompt to an existing subagent |
| No delegation surface | Work inline and say so |

Only dispatch when the user has asked for subagents or a skill you are following requires them.

## 1. The dispatch gate

Agents cost roughly 4x the tokens of working inline; multi-agent fan-outs cost roughly 15x. Delegation pays for itself only when isolation or parallelism buys something. Deciding how to dispatch is itself the first dispatch decision.

| Situation | Route | Why |
|---|---|---|
| Needs back-and-forth, or phases share heavy context (plan → implement → test on one artifact) | Inline | State dies at each subagent boundary; coupled work loses it |
| Quick targeted change; latency matters | Inline | Subagents start cold and re-gather context |
| Task needs mid-task user input | Inline | A subagent has no reliable user channel |
| Self-contained task producing verbose output you won't reference again (test runs, log digs, doc fetches, codebase searches) | One subagent | The single most valuable use: tens of thousands of tokens explored, only the distilled summary returned |
| Independent items to process the same way (many files, many candidates, research angles) | Parallel fan-out, same turn | Independence is the requirement; see §4 for sizing |
| Output needs checking | Separate verifier subagent | Producers can't grade their own work; see §5 |

Once you've decided to delegate, pick the dispatch mode:

| Mode | Use when |
|---|---|
| `is_background: true` | You don't need the result before your next action, or you are fanning out. You are notified on completion; collect with `read_subagent` (`block: true`). Tool calls that need approval and were not pre-approved are auto-denied |
| `is_background: false` (foreground) | The result gates your very next step. Only one foreground subagent can run at a time, and it can prompt the user for tool approval |

Pre-grant every permission a background task needs — otherwise a delegated edit fails while the subagent reports success. Subagents are one level deep: they cannot spawn subagents.

## 2. The delegation contract

The delegation prompt is the only thing the subagent knows about your task. It does not see this conversation, your invoked skills, or files you've read. Thin prompts cause cold-start thrash: the agent re-discovers context you already had. Every dispatch contains four parts — without an objective, an output format, tool guidance, and clear boundaries, agents duplicate work and leave gaps:

```
OBJECTIVE   — the outcome, plus how you will use the result.
              "Find where user auth is implemented; I need the pattern to
              add OAuth" not "search for auth files".
OUTPUT      — the exact deliverable shape AND a size bound.
              "Return only the failing tests with their error messages" not
              "report the test run". Default bound: a distilled summary,
              roughly 1,000–2,000 tokens, no transcripts or file dumps.
TOOLS       — which tools/sources to use and which to skip; rate-limit notes
              (e.g. "arXiv calls sequential; S2/OpenAlex parallel").
BOUNDARIES  — what's in scope vs out; exact paths, branches, identifiers;
              write scope if any.
```

Add a CONTEXT block when the agent needs state from this conversation:

- Decisions already made (so it doesn't relitigate them).
- What was already tried and failed (so it doesn't repeat it).
- For multi-dispatch chains, the goal anchor: `ORIGINAL GOAL / COMPLETED SO FAR / CURRENT SUBTASK / REMAINING PLAN` — agents drift off-goal within 10–15 steps without it (ReCAP).
- Any `AGENTS.md` rule the task depends on (e.g. "ignore vendor/"), restated in the prompt.

**Subagents don't inherit your skills.** A fresh subagent has zero awareness of skills you've used. Tell it explicitly which skill file to read, as a flat line at the top of the prompt, with the path resolved before dispatch — agents execute flat `Read(...)` lines but skip nested directives like "follow every instruction in that file":

```
Read(/abs/path/to/SKILL.md)
Read(/abs/path/to/reference.md)
```

Write the objective as an outcome, not actions:

| Question | Bad | Good |
|---|---|---|
| What outcome do I need? | "Search for files" | "Find where user auth is implemented" |
| What will I do with the result? | "Look at it" | "Understand the pattern to add OAuth" |
| How will I know it succeeded? | "It returns something" | "File paths + the approach, in ≤1 page" |

If the objective can't be stated as an outcome because the user's own intent is ambiguous, ask the user to clarify intent before dispatching. Length is fine; vagueness is not. For a long or novel brief — a new reusable agent definition, or instructions beyond a screen — invoke the `prompt-craft` skill for wording-level craft first.

## 3. Profile, model and effort

Choose the profile first:

| Profile | Use when |
|---|---|
| `subagent_explore` | Read-only discovery: file search, codebase questions, log triage |
| `subagent_general` | The subagent must edit files or run commands with side effects |
| A named profile (an `AGENT.md` in `agents/`) | A reusable role such as `code-reviewer`; its `allowed-tools` and `model` apply. If the profile is rejected as unrecognized, retry with `subagent_general` and pass the AGENT.md content in the prompt |

Model names in agent definitions use Devin short names: `opus` for decisions and tricky reasoning, `sonnet` for the workhorse default, `swe` for fast, cheap, bounded work (classification, read-only review). Raise the tier before adding runtime: a weaker model running longer is not a substitute for a stronger model. Match model to dispatch role — `swe` for lookup, `sonnet` for extract/analyze/synthesize, `opus` for writers and deciders — and leave `model` unset to inherit when unsure.

## 4. Parallel fan-out

Size the fan-out to the task — overinvestment is the classic failure:

| Task shape | Agents | Tool calls each |
|---|---|---|
| Simple fact-finding / lookup | 1 | 3–10 |
| Direct comparison | 2–4 | 10–15 |
| Complex decomposable research | up to 10, clearly divided | — |

Default ceiling 3–5 parallel agents; coordination overhead beats returns past about 3 when agents interact or refine each other's work — fully independent, non-overlapping fan-outs tolerate up to ~10 (distinction and sizing evidence in `references/patterns.md` in this skill directory).

- Delegate only large tasks that are genuinely independent and parallelizable. Do not delegate work you can finish yourself in a handful of tool calls.
- Launch all independent agents in the same turn with `is_background: true`, then collect each with `read_subagent`.
- Agents must be independent. If outputs feed each other, run them sequentially.
- Never give parallel agents overlapping write scopes.
- Group fan-out by rate-limited resource (parallel agents hammering one API produce 429s).
- Each returned summary lands in your window — five verbose reports refill the context you were protecting. The OUTPUT bound in every contract is what keeps fan-in cheap.

## 5. Verification dispatch

Never have the producing agent validate its own output — models catch fewer than half of their own errors (evidence in the verifier reference). Verification is a separate dispatch with three rules:

1. **Deterministic checks first.** Tests, typecheck, lint, and builds run before any LLM judgment, and their results go to the verifier as raw output.
2. **No intent framing.** The verifier dispatch carries no plan context, no "this implements X", no progress narrative — conclusion framing can collapse defect detection almost entirely. Hand it the artifact, the checks, and the acceptance criteria. Nothing else.
3. **Verifier may be a weaker model.** Checking is easier than producing; downgrade one tier (`opus` producer → `sonnet` verifier). For correctness-critical code, pair the verifier with deterministic checks.

Do not add a standing "always spawn a checker" instruction to working loops; commission a deliberate, independent verification dispatch for high-stakes artifacts.

Ask for coverage, not pre-filtered findings: report every issue including low-severity or uncertain ones, with confidence and severity per finding — a separate step filters. Cap verify→revise at two rounds, then escalate to the user.

Template and evidence: `references/verifier-dispatch.md` in this skill directory.

## 6. Failure modes

When a dispatch goes wrong, fix the prompt before the model — prompt engineering on the orchestrator is the primary lever in every failure class.

| Failure | Mechanism | Fix |
|---|---|---|
| Cold-start thrash | Thin delegation prompt; agent rediscovers known context | Front-load paths, decisions, failures into CONTEXT (§2) |
| Results too narrow | Over-constrained prompt | Remove constraints first; don't add more |
| Results too broad / wrong focus | Vague objective or misleading context | State the outcome plus how you'll use it |
| Return bloat | No output bound | Size-bound every OUTPUT ("only the failing tests…") |
| Duplicate / gapped fan-out | Missing boundaries between agents | Explicit non-overlapping scopes per agent |
| Goal drift in chains | No anchor; drift sets in within 10–15 steps | Goal-anchor block in every chained dispatch (§2) |
| Lost state at handoff | 42% of multi-agent failures are handoff context loss (VulnBot) | Summarize state + original goal + tried-and-failed at every handoff |
| Retry loop | No failure memory | List failed approaches; after 2 failures force a categorically different strategy, then escalate |
| Silent edit failure | Background subagent had a tool call auto-denied | Pre-approve the tools, run it in the foreground, or keep approval-gated edits in the parent |
| Quit-early / fabricated done | Agent reports completion without evidence | Require evidence per claim in OUTPUT; verify via §5 |
| Shallow results on hard task | Model or effort too low | Raise the tier (§3); if single attempts still fail, dispatch 3–5 short scoped attempts and majority-vote (`references/patterns.md` §2) |
| Subagent context overflow | Oversized delegated job | Scope to fit; split the task, not the window |

## 7. Going deeper

See the reference pointers given inline near the top of this file (mechanics, patterns, verifier-dispatch).

Authoring a reusable subagent `AGENT.md` definition — file structure, frontmatter, and evals → the `skill-creator` skill; its prompt body → the `prompt-craft` skill.
