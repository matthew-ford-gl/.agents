---
name: compromise-scenarios
description: "Writes a compromise-scenarios ('war game') security document for any repository: what an attacker gains if each key, secret, identity, client or device is compromised, the blast radius, what already limits it, how it is detected, contained and recovered, and a gap register to triage into fixes, safety mechanisms or runbooks. Produces the same fixed 13-section structure in every repo and validates it with a script. Use when asked for compromise scenarios, a blast-radius or 'what if the key leaks' analysis, a key or secret compromise runbook, or a security war game. Not for: code vulnerability reviews (use security-audit), PR gating (use review-pr), or writing the fixes themselves (use adr-drafter or plan-task once gaps are chosen)."
argument-hint: "[path or area to scope, optional]"
---

Write the compromise-scenarios document for this repository. Scope: $ARGUMENTS

The output is one markdown file with a fixed structure, so every repository produces the same document whatever its stack.
The structure lives in `references/document-template.md` and the investigation method in `references/method.md`. The
skill is read-only on everything except the one file it writes, and it never prints a secret value (see "Safe commands"
in `references/method.md`).

## 1. Set up

1. Read `references/document-template.md` and `references/method.md` now.
2. Find the repository's conventions: where security documents live (default `docs/security/`), the markdown lint
   config, ADR locations, and any existing security documents or threat models. If `compromise-scenarios.md` already
   exists, read it and update it instead of starting again.
3. Name the product, and decide scope. If `$ARGUMENTS` names an area, limit the inventory and scenarios to it and say
   so in the top blockquote.

Done when you know the output path, the product name and the scope.

## 2. Investigate

Follow the discovery table and per-item questions in `references/method.md`. Build, in this order:

1. The inventory: every key, secret and identity that makes a trust decision, with who can use it today.
2. The trust map: who trusts whom, and where each verifier gets its keys.
3. What already holds: controls, each with a file reference.
4. The attacker's view: what a valid credential lets someone do, and what else they need to use it.

Read the decisive file for every claim you plan to label Code, and label anything else Doc, Inferred or Unknown. Check
the definition of any built-in role or policy a scenario depends on. Compare decisions in ADRs with what the
infrastructure code actually creates, and record disagreements as gaps.

Done when every inventory row has a "usable by today" answer taken from role or policy definitions, not memory.

## 3. Draft

Write the document from the template exactly, with the repository's own content:

- Scenarios: S0 is the whole primary store read; then one per item chosen by the rules in `references/method.md`; the
  last is `Not yet assessed`.
- Each scenario fills every label. If detection or recovery does not exist, say "none" or "Gap" and why; never omit the
  label.
- Each gap found gets one `G-nn` row in section 9, referenced by the scenarios it affects.
- Section 8 is an ordered recovery for the worst case, marking what is blocked and by which gap.
- Section 12 proposes tests for a non-production environment. Propose them; do not run them.
- Put everything that depends on state outside the repository in section 11, with the exact check.

Keep prose short and factual, with no speculation that lacks an Inferred or Unknown label.

Done when every section of the template is present and every placeholder is replaced.

## 4. Validate

1. Resolve Python 3 (`python3`, then `python`, then `py -3`) and run the structure checker. Fix every finding:

   ```bash
   <python> <skill-dir>/scripts/check_structure.py <path-to-document>
   ```

   The checker verifies headings, table columns, scenario labels, gap references and anchors. It cannot judge whether
   a claim is true, so re-read each Code label against its file.

2. Run the repository's markdown lint if it has one, and fix findings.
3. Confirm each Unknown or outside-the-repository item is in section 11, and each claim labelled Code names a file that
   exists.

Done when the checker prints `OK` and lint is clean.

## 5. Report

Tell the user, briefly:

- the file written and the review date
- the scenarios, with their status and severity, as a short table
- the three to five highest-severity gaps and the suggested first fixes
- what could not be verified and where that is recorded

Offer next steps without starting them: draft ADRs for the chosen gaps (`adr-drafter`), write the runbooks, or run the
section 12 tests. Do not change code or infrastructure as part of this skill.

Done when the report has been given and no file other than the document has been changed.

## Updating an existing document

When a gap is closed or the code changes, update the scenario text, set the gap's status (Done or Accepted) and change the
review date only after re-checking claims against source. Keep gap IDs stable; never delete or reuse one. Rerun the
checker.

Done when the checker prints `OK` and the changed scenarios reflect the new state.
