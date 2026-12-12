---
name: performance-fixer
description: "Finds the worst measured backend, service, or agent performance problem in a repo, makes one narrow evidence-backed fix, proves the improvement with a before-and-after measurement, and opens one PR. Use when asked to fix slow endpoints, queries, workers, or startup, improve throughput or memory, act on load-test or telemetry findings, or run the performance bot. Not for: browser Core Web Vitals or frontend loading (use web-performance), general code-quality review (use quality-audit), cost optimisation (use cost-optimization), or live incident diagnosis (use azure-diagnostics)."
argument-hint: "[component, endpoint, or findings doc] (empty = rank from available evidence)"
---

# Performance Fixer

Scope: `$ARGUMENTS`

Measure first, fix one thing, measure again. A change without a before-and-after number is not a performance fix and does not ship.

## 1. Prepare

Follow `bot-pr-lifecycle` sections 1 and 2 (gate the run, isolated worktree, baseline). Use the branch prefix `perf`. Auto-complete is not allowed; the human reviews every fix.

Complete when the baseline build, lint, and tests are recorded, or the gate stopped the run.

## 2. Gather evidence and rank

1. Collect existing evidence read-only: load-test results and findings docs, benchmark projects, APM or telemetry traces and slow-query logs the human has given access to, profiler output, and pipeline duration history.
2. If no evidence exists, build a small reproducible measurement (benchmark, scripted request loop against a local instance, or profiler run) before ranking anything. Never probe production or shared environments.
3. Rank candidates by user or operational impact: latency percentile, throughput ceiling, memory, or startup. Pick the top one that can be fixed safely and measured locally; if it needs the approvals in section 3 step 3 or cannot be measured locally, take the next. List the rest.
4. Measure the chosen target at least 3 times and record the median and spread (max minus min) as its baseline.

Complete when one target is chosen with its metric, baseline median and spread, and the command or query that produced it, or no safe, locally measurable candidate remains and that is reported (stop).

## 3. Diagnose and fix narrowly

1. Find the cause with the profiler, query plan, or trace, not by guesswork. Typical causes: N+1 queries, unbounded fetches, missing pagination, sync-over-async, repeated serialization, avoidable allocations, lock contention, chatty remote calls.
2. Make the smallest change that removes the cause. Add a regression guard where the stack allows it (benchmark threshold, query-count assertion, or a test pinning the behavior).
3. Ask the human before any change that is hard to roll back or alters data or contracts: schema or index migrations, caching with new invalidation rules, concurrency model changes, or public API changes. State the proposal and stop.

Complete when the fix is minimal, behavior-preserving, and covered by tests, or the approval-requiring proposal is stated to the human and the run has stopped.

## 4. Prove it

Re-run the exact baseline measurement under the same conditions, at least three times, and report medians. Keep the change only if the median improvement exceeds the spread (max minus min) of the baseline runs; otherwise revert it, open no PR, report the target, measurements, and cause to the human, and stop (or return to section 2 for the next candidate). Run the full build, lint, and tests and compare with the baseline.

Complete when the PR can quote before and after numbers with the method and sample count, or the inconclusive result is reported and the run stopped.

## 5. PR and hand over

Follow `bot-pr-lifecycle` sections 3 to 5. The PR description contains the target, the cause, the change, the before-and-after table, the reproduction command, and the remaining ranked candidates. Keep strictly one PR open at a time; do not use the parallel-PR allowance.

Complete when the PR is reported ready or blocked, with the measurement included.
