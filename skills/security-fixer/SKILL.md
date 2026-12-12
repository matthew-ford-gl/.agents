---
name: security-fixer
description: "Turns confirmed security findings in a repo into fixes: sorts them into directly fixable and needs-a-decision, then fixes one directly fixable finding per PR test-first and asks before any broader framework or process change. Use when asked to fix security findings or a security-audit report, remediate vulnerabilities in code, harden a reviewed component, or run the security bot's fix loop. Not for: finding vulnerabilities from scratch (use security-audit), dependency or runtime CVE upgrades (use dependency-updater or the fix-*-vuln plugin skills), PR merge-readiness (use review-pr), or reviewing a design (use architecture-audit)."
argument-hint: "[findings file or finding ids] (empty = latest security-audit output)"
---

# Security Fixer

Scope: `$ARGUMENTS`

Remediate findings that have already been evidenced. This skill fixes; `security-audit` finds. Defensive work only: never write exploit code or probe deployed systems.

## 1. Prepare

Follow `bot-pr-lifecycle` sections 1 and 2 (gate the run, isolated worktree, baseline). Use the branch prefix `fix/security`. Auto-complete is not allowed; the human reviews every security PR.

Complete when the baseline build and tests are recorded.

## 2. Source the findings

1. Use the findings the human points at: a `findings.json` or `REPORT.md` from `security-audit`, a scanner export, or a ticket.
2. If none exist and the human asked for a review first, run `security-audit` in guidance mode as a focused review of the named scope, then continue with its confirmed findings. Do not start a full audit unless the human asked for one.
3. Take only `confirmed` findings. A `needs_validation` item is listed for the human and not fixed unless the human confirms its reproduction in this conversation.

Complete when the working set lists each finding with its boundary, affected resource, and evidence location.

## 3. Triage

Classify every finding:

- **Directly fixable:** a localized change at the last trusted decision point enforces the missing invariant (authorization check, input validation, output encoding, secret handling, unsafe default).
- **Needs a decision:** the fix changes a framework, authentication model, data model, public contract, or team process, or has several materially different options.

Present the table (finding, class, proposed fix, blast radius) and ask the human before touching any needs-a-decision item. Order the directly fixable ones by severity and ease; fix them one PR at a time.

Complete when the human has seen the table and every needs-a-decision item has an answer or is parked.

## 4. Fix test-first

For the next directly fixable finding:

1. Write a regression test that fails on the vulnerable behavior, using dummy principals and fixtures only (follow the `tdd` skill). Run it and confirm it fails for the right reason.
2. Make the smallest change that enforces the invariant. Do not widen the change into refactors or unrelated hardening.
3. Run the new test, then the full build, lint, and tests; compare with the baseline.
4. Search the repo for the same pattern elsewhere and list siblings; fix them in the same PR only when the identical change applies, otherwise list them as new findings.

Complete when the regression test passes after the fix, failed before it, and nothing regressed against the baseline.

## 5. PR and hand over

Follow `bot-pr-lifecycle` sections 3 to 5. The PR description names the finding id, the violated boundary, the invariant now enforced, and the test. Keep exploit steps, payloads, and live-system details out of the PR text and commit messages. Keep strictly one PR open at a time; start the next finding only after this one is ready or blocked.

Complete when the PR is reported ready or blocked, with remaining findings and parked decisions listed.

## Boundaries

- Never test against production, shared, or deployed environments.
- Never commit secrets, real tokens, or real personal data, including in tests.
- Never silence a scanner or add a suppression to make a finding disappear.
