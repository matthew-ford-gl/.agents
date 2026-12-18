# Spawning Mechanism

Read this file at Phase 5 in `SKILL.md`, right before launching the three review agents.

Use the Devin CLI mechanism for parallel agents:

- Spawn each agent with `run_subagent`, `profile: "subagent_general"`,
  `is_background: true` for all three agents, then collect each with `read_subagent`
  (`block: true`) once all three have been launched.
  - Read each agent's AGENT.md (resolved in Phase 4) and pass its full content as part
    of the task prompt, since the custom reviewer names may not be recognised built-in profiles.
  - **Profile fallback**: if a named profile is rejected as unrecognized, retry using
    `profile: "subagent_general"` with the agent's AGENT.md content in the prompt.
  - **Halt on failure**: if an agent fails to start even after the fallback attempt, STOP
    and tell the human which agent could not run and why.

Launch all three simultaneously — do not wait for one to finish before starting the next.
