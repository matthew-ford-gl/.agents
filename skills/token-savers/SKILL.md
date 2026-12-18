---
name: token-savers
description: "Explains the RTK and Caveman token savers, then installs only their local-only parts on Windows, Linux or macOS after the user approves. Use when asked about saving tokens, cutting agent cost or context, 'what is RTK', 'what is caveman', or to install, check or remove RTK or Caveman. Not for: Caveman Cloud, adaptive model routing, rtk-proxy, building Caveman middleware into an app, or tuning prompts (use prompt-craft)."
argument-hint: "[explain | install | status | uninstall]"
model: sonnet
---

# Token savers: RTK and Caveman

Two free tools that cut tokens. Neither is installed without an explicit yes.

| | RTK | Caveman skill | Caveman CLI (optional) |
|---|---|---|---|
| Cuts | Shell output the agent reads (git, tests, ls, grep). Up to ~90% of that output | Words the agent writes. ~65% less reply text; little effect on total cost | Tool output, logs, JSON and diffs before the model reads them |
| How | Single binary plus an agent hook that rewrites `git status` to `rtk git status` | A skill/rule file | Local proxy and wrapper (`caveman run -- devin`) |
| Needs | Nothing else | Node 18+ | Node 22.13+ |
| Licence | Apache-2.0 + BUSL-1.1 (`rtk-oss` edition is Apache-2.0 only) | Apache-2.0 | Apache-2.0 |

Savings claims are vendor figures. RTK counts only bash output, and the saving shrinks once prompt, history and output tokens are included.

## Local-only boundary

Install only these:

- RTK binary and agent hook. Telemetry ships off; verify it.
- Caveman skill (`npx skills add`). No Caveman code runs at runtime.
- Caveman CLI only if the user asks, with telemetry forced off first.

Never install or enable: `rtk-proxy`, `caveman login`, adaptive model selection/router, Caveman Cloud, or `rtk telemetry enable`. The Caveman CLI telemetry is on by default (opt-out), so every CLI command below runs with `DO_NOT_TRACK=1`.

Installs do download from GitHub, npm, winget or brew. Say so. No prompts, code or command output are sent anywhere by these tools; the model provider still sees whatever the agent sends it today.

## Workflow

### 1. Explain and detect

Show the table above in two or three sentences, then detect state:

```sh
rtk --version && rtk gain     # gain must print a dashboard; otherwise wrong "rtk" (Rust Type Kit) or missing
rtk telemetry status
node --version
caveman --version
```

Detect OS (`uname -s`, or Windows) and whether Devin CLI is installed. Also check for an existing `rtk hook` entry in `~/.claude/settings.json` and the Devin config `hooks` key, so a re-run does not add a second hook.

Done when you can state per tool: installed / missing / wrong package.

### 2. Get approval

Ask the user, using `ask_user_question` where available:

- Which of RTK, Caveman skill, Caveman CLI to install (default: RTK + Caveman skill).
- Whether to wire up Devin CLI.
- RTK edition: full or `rtk-oss` (Apache-2.0 only).

Stop on no. Do not install on silence. Before each mutating step below (installer command, settings edit, `npm install -g`, `caveman setup`), show the exact command or diff and wait for a yes. Complete when the user's choices are recorded.

### 3. Install RTK

Skip if `rtk gain` already works. Pick by OS; use `RTK_EDITION=oss` or `rtk-ai/tap/rtk-oss` for the Apache edition.

| OS | Command |
|---|---|
| Windows | `winget install rtk-ai.rtk` (open a new shell for PATH). Optional: `winget install BurntSushi.ripgrep.MSVC` since some filters need `rg` |
| macOS / Linux | `brew install rtk-ai/tap/rtk` if brew exists, else download `https://raw.githubusercontent.com/rtk-ai/rtk/master/install.sh` to a temp file, show it to the user, and run it only after approval (installs to `~/.local/bin`; add to PATH). Never pipe it straight into `sh` |

Never `cargo install rtk` (wrong crate); use `cargo install --git https://github.com/rtk-ai/rtk --branch master rtk` if cargo is the only route.

Then wire Devin CLI if the user chose it. `rtk init --help` has no `devin` target, so use the default `claude` target:

1. `rtk init -g --show` previews the hook and names the file it edits (`~/.claude/settings.json`, which Devin CLI also reads by default). State that file and get approval.
2. Run `rtk init -g`. It writes a `PreToolUse` hook with matcher `Bash` running `rtk hook claude`. Devin's shell tool is named `exec`, so that hook never fires as written.
3. Back up the file, then change the matcher to `Bash|exec`. Alternatively add the same `PreToolUse` entry under the `hooks` key of the Devin config (`~/.config/devin/config.json`; `%APPDATA%\devin\config.json` on Windows). Show the diff and get approval before editing.
4. A later `rtk init -g` may reset the matcher; re-check it after any RTK upgrade.

The hook fires only on shell (`exec`) tool calls, not built-in read/grep/glob. The agent must be restarted.

Done when `rtk --version` and `rtk gain` succeed, `echo '{"hook_event_name":"PreToolUse","tool_name":"exec","tool_input":{"command":"git status"}}' | rtk hook claude` prints `updatedInput` with `rtk git status`, the matcher covers `exec`, a real `git status` in a restarted Devin session raises the `rtk gain` command count, `rtk telemetry status` shows `enabled: no`, and `rtk init -g --show` reports the hook configured.

### 4. Install the Caveman skill

Requires Node 18+. Run with telemetry env off:

```sh
DO_NOT_TRACK=1 DISABLE_TELEMETRY=1 npx skills add JuliusBrussee/caveman -g
```

PowerShell: `$env:DO_NOT_TRACK=1; $env:DISABLE_TELEMETRY=1; npx skills add JuliusBrussee/caveman -g`.

Add `-a <agent>` per chosen agent (`devin`, `codex`, `gemini-cli`, `windsurf`, `cline`, ...); without it the installer asks. Do not use the unified `install.sh`/`install.ps1` one-liner: it also wires hooks and plugins for every detected agent.

The skill does not auto-start for most agents; tell the user to type `/caveman` (`$caveman` in Codex) and say `stop caveman` to end it. To make it default, put `{"defaultMode": "caveman"}` in `~/.config/caveman/config.json`.

Done when `~/.agents/skills/caveman/SKILL.md` (or the directory the installer reports) exists. In Devin, the skill may also be activated by Caveman's own `SessionStart`/`UserPromptSubmit` hooks if present in `~/.claude/settings.json`.

### 5. Install the Caveman CLI (only if requested)

Requires Node 22.13+. Set the opt-out before the first command:

```sh
export DO_NOT_TRACK=1
npm install -g @caveman-ai/cli
caveman telemetry off
caveman setup --install      # signed, checksummed binaries into ~/.caveman/bin
caveman telemetry status     # must show off
```

PowerShell: `$env:DO_NOT_TRACK=1`, same commands. Persist the opt-out for hooks started outside a shell: `caveman telemetry off` writes `~/.caveman-cloud/config.json`.

Use `caveman wrap <agent>` for one-off sessions with no persistent config changes. Avoid `caveman <agent>` unless the user accepts it persistently enables the integration (undo: `caveman disable <agent>`). Never run `caveman login`, and decline any prompt to enable model routing.

Done when `caveman telemetry status` reports off and `caveman setup` shows required binaries installed.

### 6. Report

State: what was installed, versions, which agent files changed (including `~/.claude/settings.json`, which Devin CLI loads), telemetry status for each tool, and that a restart is needed. If any step failed, say which and what was left half-done. Complete when that report has been given.

## Status and uninstall

- Status: step 1 commands plus `rtk gain` and `caveman stats`.
- Uninstall RTK: remove the hook first (`rtk init -g --uninstall`, then check that no `rtk hook` entry remains in `~/.claude/settings.json` or the Devin config `hooks` key), then remove the binary: `winget uninstall rtk-ai.rtk` or `brew uninstall rtk` or delete `~/.local/bin/rtk`.
- Uninstall Caveman: `caveman disable <agent>` if used, `npm uninstall -g @caveman-ai/cli`, delete `~/.caveman` and `~/.caveman-cloud`, remove the skill with `npx skills remove caveman -g` (check `npx skills --help` first) or delete its folder from the agent's skills directory.
- Confirm before deleting any directory.

## Known limits

- Caveman skill token savings apply to replies only; the effect on total cost is small.
- Docs were read, source was not audited. For a stricter guarantee, run with outbound traffic monitored or firewalled except to the model provider.
