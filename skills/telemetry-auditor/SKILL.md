---
name: telemetry-auditor
description: "Audits a repo's logging, tracing, and metrics against its telemetry standards and fixes gaps in focused PRs, one at a time. Use when asked to review observability or telemetry, check OpenTelemetry or logging against standards, fix missing correlation, noisy logs, console logging, or exporter configuration, or run the telemetry bot. Not for: live incident diagnosis (use azure-diagnostics or troubleshoot-observability), Azure App Insights SDK setup guidance (use appinsights-instrumentation), alert-rule design, or fixing a failing test (use test-failure-triager)."
argument-hint: "[standards doc path] [component scope] (empty = discover standards, audit whole repo)"
---

# Telemetry Auditor

Scope: `$ARGUMENTS`

Make telemetry thorough, filterable, and consistent with the standards the team already wrote. The standards document is the source of truth; do not invent a house style.

## 1. Prepare

Follow `bot-pr-lifecycle` sections 1 and 2 (gate the run, isolated worktree, baseline). Use the branch prefix `chore/telemetry`. Auto-complete is not allowed; the human reviews every change.

Complete when the baseline build and tests are recorded.

## 2. Locate the standards and scope

1. Find the telemetry standards: the path in `$ARGUMENTS`, then `docs/telemetry-standards.md` or similar in this repo, then a standards repo named in `AGENTS.md`. If none is found, ask the human for the document; if none exists, propose a minimal default (structured logs, trace and correlation propagation, no secrets or personal data in telemetry) and proceed only once the human confirms it.
2. If `$ARGUMENTS` names a component scope, limit the in-scope components to it. Read the repo's stated exclusions (for example components that must not export telemetry) and treat them as out of scope.
3. Map the current setup: exporters and endpoints, SDK and configuration, log levels, console logging in containers, resource attributes, sampling, and where spans and metrics are created.

Complete when the standards document, the exclusions, and the current setup are each named with file paths.

## 3. Audit

Check each in-scope component against the standards, citing file and line:

- structured logs with consistent keys, levels used correctly, and no console logging in containerised runtimes except before logging initialises or for critical errors;
- trace and correlation context propagated across HTTP, queue, and background-job boundaries;
- spans and metrics on key boundaries, with stable names and low-cardinality attributes;
- secrets, tokens, connection strings, and personal data absent from logs, spans, and attributes;
- noise: per-request debug logs at information level, duplicate logs for one event, high-cardinality labels;
- exporter and resource configuration present and driven by configuration rather than hard-coded endpoints.

Rank gaps by risk (data leakage first, then missing correlation, then noise and style). Do not read or query live telemetry stores unless the human supplied access for this task.

Complete when every gap has evidence, a standards reference, and a rank.

## 4. Fix one focused gap

1. Pick the top gap that a single PR can close without changing business behavior. Group same-cause occurrences (for example one logging pattern) into that PR.
2. Implement the fix, add or update tests where telemetry output is testable (log capture, in-memory exporter), and keep configuration in the repo's normal config path.
3. Run build, lint, and tests; compare with the baseline.

Complete when the change closes its gap, introduces no new data-exposure risk, and matches or beats the baseline.

## 5. PR and hand over

Follow `bot-pr-lifecycle` sections 3 to 5. The PR description cites the standard clause addressed, shows before and after examples of the telemetry output (scrubbed of any real identifiers), and lists remaining ranked gaps. Keep strictly one PR open at a time. One run closes one gap: list the remaining ranked gaps for later runs and stop.

Complete when the PR is reported ready or blocked, with the remaining gaps listed.
