# Subagent platform mechanics — Devin CLI

Platform facts for dispatching subagents and writing reusable agent definition files.

## Contents

1. [The run_subagent tool](#1-the-run_subagent-tool)
2. [Built-in profiles](#2-built-in-profiles)
3. [Custom agent definitions](#3-custom-agent-definitions)
4. [Enforce boundaries at the schema level](#4-enforce-boundaries-at-the-schema-level)
5. [What a subagent receives](#5-what-a-subagent-receives)
6. [Background, foreground, resume](#6-background-foreground-resume)
7. [Gotchas](#7-gotchas)

## 1. The run_subagent tool

- `run_subagent` takes `title`, `task`, `profile`, `is_background`, and optionally `resume` (an agent ID from an earlier call, so the new prompt continues that subagent's transcript).
- `read_subagent` takes `agent_id`, `block`, and `timeout`. With `block: true` it waits for completion; it never interrupts a running subagent.
- Background subagents notify the parent on completion. At most one foreground subagent runs at a time; launch background subagents first when mixing both.
- Subagents are one level deep: a subagent cannot spawn subagents, so any orchestration must happen in the parent session.

## 2. Built-in profiles

| Profile | Tools | Notes |
|---|---|---|
| `subagent_explore` | Read-only (grep, glob, read, web_search) | Codebase exploration and research |
| `subagent_general` | Full (read, write, edit, exec) | Foreground can prompt for tool approval; in the background unapproved tools are auto-denied |

Named profiles from `agents/<name>/AGENT.md` (for example `code-reviewer`, `architect`) are also accepted as `profile` values when the runtime recognizes them; if one is rejected, retry with `subagent_general` and put the AGENT.md content in the prompt (observed behaviour; confirm with `run_subagent` errors).

## 3. Custom agent definitions

An agent is a folder with an `AGENT.md` under `.devin/agents/<name>/` (project) or `~/.agents/agents/<name>/` (user). Only `name` and `description` are required.

| Field | Notes |
|---|---|
| `name` | Lowercase letters + hyphens |
| `description` | When the agent should be used |
| `model` | Devin short name: `opus`, `sonnet`, or `swe`. Omit to inherit |
| `allowed-tools` | Allowlist, enforced by the runtime. **Trap: omitting it grants every tool, including write tools** |

## 4. Enforce boundaries at the schema level

Enforce role limits with `allowed-tools`, not prompt instructions. A reviewer that has no write tools cannot write — the violation is impossible rather than merely discouraged.

| Agent role | Schema enforcement |
|---|---|
| Planner / researcher | Read-only tools (`read`, `grep`, `glob`). No file writes, no shell |
| Reviewer / verifier | Read + analysis tools; `exec` only if it must run tests. No edit/write |
| Executor | Full tool access, but BOUNDARIES in the delegation prompt scope it to approved paths |
| Validator | Read + test execution. No source modification |

## 5. What a subagent receives

1. Its own system prompt (the agent definition body, or the built-in profile prompt).
2. The delegation message you wrote (`task`).

It does NOT receive: your conversation history, skills you invoked, or files you've read. The delegation prompt is the only channel in. Restate any `AGENTS.md` rule the task depends on and pass file content or absolute paths explicitly.

## 6. Background, foreground, resume

- Background (`is_background: true`) suits fan-out and long work. Tool calls that would need user approval are auto-denied, so pre-approve what the task needs.
- Foreground (`is_background: false`) suits a result that gates your next step and can prompt for approval.
- To continue a finished subagent's work, call `run_subagent` with `resume` set to its agent ID and a new prompt; alternatively re-dispatch fresh and put the resume context (what it found, where it stopped) in the new delegation prompt.
- An oversized delegated job degrades before it finishes — scope the task to fit. Instruction-following also degrades with raw context length, so keep compositional sub-tasks (citation, re-ranking, synthesis) to short windows by design.

## 7. Gotchas

- **Definition reload.** File-based agent definitions are most reliably picked up at session start; restart after editing one on disk (observed, not documented).
- **Spawn-bias.** Models oscillate between over-delegating (spawning a subagent where a direct grep suffices) and under-delegating (iterating serially over a fan-out-shaped task). State trigger conditions in both directions when writing orchestration prompts: when to spawn AND when to work directly.
- **URL-embedded injection.** Models follow URL-embedded injections in untrusted tool output at markedly higher rates than plain-text ones. Strip URL fragments/anchors from untrusted output before navigation, treat untrusted URLs as tool-call arguments behind the schema gate, and log navigated URLs (numbers: the prompt-craft skill's safety reference).
