# QA doc templates

Use only when a `docs/qa/` file does not exist or must be restructured. Match the repo's markdown lint rules and line endings (LF).

## strategy.md

- Status banner (draft or approved, and what `TODO`s remain)
- Overview and mandate
- Goals
- Scope: in scope, out of scope
- Shift-left testing approach: table of Stage / Feedback loop / Quality controls (local, PR, integration, pre-production, scheduled)
- Tooling: table of Area / Current tooling / Notes and gaps
- Environments: table of Environment / Branch / Path / Purpose
- Ownership and operating model: roles, approval rules, review cadence
- Related documents

## gap-analysis.md

- Purpose
- Current vs desired state: table of QA domain / Current (observed, with source) / Desired
- Gap register: `GAP-nn` / Gap / Severity / Evidence / Impact / Status
- Open questions

## kpi-report.md

- Reporting window, date, data sources
- Executive summary: overall status, key wins, top risks, actions needing approval
- Metric tables: Metric / Definition / Data source / Baseline / Current / Target / Status
  - Defect and reliability: defect escape rate, change failure rate, MTTD, MTTR
  - Test and automation: coverage per solution, flaky-test rate, PR gate pass rate, p50 and p95 gate duration
  - Delivery and security: deployment frequency, security gate pass rate, dependency audit findings
- Measurement caveats: per metric, window, n, query or command

## prioritized-plan.md

- Prioritisation criteria
- Initiative table: Rank / `INIT-nn` / Initiative / Priority / Addresses / Rationale / Dependencies / Owner / Target
- Dependency overview (text graph)
- Execution workflow: assess and propose, approve, implement in scoped PRs, measure
- Next steps
