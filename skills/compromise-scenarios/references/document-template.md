# Document template

The output must follow this skeleton exactly: same H1 pattern, same 13 H2 headings in this order, same table columns,
same scenario labels. `scripts/check_structure.py` enforces it. Replace `<angle brackets>` and the example rows; keep
everything else. Write the file as `docs/security/compromise-scenarios.md` unless the repository already keeps security
documents somewhere else.

Contents: [Top of file](#top-of-file) | [Sections 1 to 6](#sections-1-to-6) | [Section 7: scenarios](#section-7-scenarios)
| [Sections 8 to 13](#sections-8-to-13) | [Rules the checker enforces](#rules-the-checker-enforces)

## Top of file

```markdown
# <Product> compromise scenarios: exposure, blast radius and response

> **Deliverable type:** Compromise-response analysis. For each key, secret or identity that <Product> trusts, it records
> what an attacker gains if it is compromised, what limits them, what we can detect, how we contain and recover, and
> where today's answer has gaps.
>
> **Companion documents:** <links to the ADRs, threat model, runbooks that exist in this repo>
>
> **Last reviewed against source:** <YYYY-MM-DD>. Every claim carries an evidence label. Claims that cannot be proven
> from this repository are listed in [section 11](#11-unverified-assumptions) and are not treated as controls.
```

## Sections 1 to 6

Section 1 is fixed text: copy it verbatim from the last produced document, or from this block.

```markdown
## 1. How to read this document

**Answer status** for each scenario:

| Status | Meaning |
| --- | --- |
| Holds | A control exists in code or infrastructure and limits the damage as described. |
| Partial | A control exists but has a hole, or only works under conditions we cannot prove. |
| Gap | No mechanism exists. Recovery is manual, fleet-wide, or impossible without a code change. |

**Severity** combines impact and reach:

| Severity | Meaning |
| --- | --- |
| Critical | Fleet-wide or multi-tenant compromise with no clean recovery. |
| High | Multi-site or multi-tenant exposure with costly recovery. |
| Medium | Single-site exposure, or a strong control is missing. |
| Low | Limited value to an attacker. |

**Evidence labels** used throughout:

- **Code**: read in the repository on the review date, with the file named.
- **Doc**: stated in an ADR or other document; the code was not read for this document.
- **Inferred**: reasoned from the above; needs a test or a read before it is relied on.
- **Unknown**: not yet looked at. Listed so it is not forgotten.

**Gap IDs** (`G-nn`) are collected in the [gap register](#9-gap-register) so each can be turned into a fix, a safety
mechanism or a runbook. Each gap is tagged **code**, **infra**, **runbook** or **verify**.
```

Sections 2 to 6:

````markdown
## 2. Trust map

```mermaid
flowchart LR
    A["<component>"] -->|"<role or credential>"| B{{"<vault or store>"}}
```

Trust anchors, in the direction the client trusts:

| Direction | Trust anchor | Where the private half lives | Where the public half lives | Evidence |
| --- | --- | --- | --- | --- |
| <who trusts whom> | <key, token or cert> | <store> | <where verifiers hold it> | Code: `<file>` |

Properties worth keeping in mind:

- <one fact per bullet, each with an evidence label>

## 3. Key and secret inventory

<One sentence saying the "usable by" column is a fact about current role assignments, not about need.>

| Secret or key | Purpose | Used by | Usable by today | Rotation today |
| --- | --- | --- | --- | --- |
| `<name>` | <what it protects> | <workload> | <every identity and group with a role that reaches it> | <mechanism and its known problems> |

## 4. What already holds

| Control | Evidence | Effect |
| --- | --- | --- |
| <control> | Code: `<file>` | <what an attacker can no longer do> |

## 5. Cross-cutting findings

These are the reasons a single compromise is usually worse than it looks.

1. **<Finding> (G-nn).** <Fact, with evidence, that raises many blast radii.>

## 6. What a valid credential lets an attacker do

### 6.1 <Primary credential, for example a valid signature, token or key>

<The checks the victim applies, then a table of what an accepted credential can do per platform, then the delivery
path the attacker also needs.>

### 6.2 <Second credential type, if any>

<What it grants.>
````

## Section 7: scenarios

The section opens with the index table, then one H3 per scenario. Scenarios are numbered from S0 without gaps. S0 is
always "the whole primary store is read" (the main vault, key store or secret store). The last scenario is always
`Not yet assessed`.

```markdown
## 7. Scenarios

| ID | Scenario | Status | Severity |
| --- | --- | --- | --- |
| S0 | <title> | Gap | Critical |

### S0: <title>

**Status:** Gap | **Severity:** Critical | **Gaps:** G-03, G-04

**Compromised:** <what is compromised and by whom>

**Exposure:** <what the attacker learns or holds>

**Attacker capability:** <what they can do, with a table where there are several chains>

**What limits the attacker:** <existing controls, each with an evidence label>

**Detection today:** <what would notice it, or "none" and why>

**Recovery today:** <what the operator can do right now, and what is blocked>

**Interim runbook:** <optional: steps usable before the fix lands>

**Fix direction:** <gap IDs and the shape of the fix>
```

Rules for the block above:

- The status line is exactly `**Status:** <Holds|Partial|Gap> | **Severity:** <Critical|High|Medium|Low> | **Gaps:** <G-nn, G-nn or none>`.
- Labels appear in this order: Compromised, Exposure, Attacker capability, What limits the attacker, Detection today,
  Recovery today, Interim runbook (optional, only there), Fix direction.
- The index row must match the section: same title, status and severity.
- The final scenario has the same status line, then a table of candidates and the question to answer for each:

```markdown
### S<n>: Not yet assessed

**Status:** Gap | **Severity:** Medium | **Gaps:** G-nn

Not read in this pass, recorded so they are triaged rather than forgotten.

| Candidate | Question to answer |
| --- | --- |
| <area> | <question> |
```

## Sections 8 to 13

```markdown
## 8. Recovery order for the worst case

The worst case is <the scenario ID and why>. The order limits damage first, then removes persistence. Steps marked
**blocked** cannot be done safely until the named gap is closed.

1. **<Action>.** <How, and the side effect to watch.>
2. **<Action>.** <Text ending with **Blocked** by G-nn when it cannot be done safely yet.>

## 9. Gap register

Use this as the working list. Type is **code**, **infra**, **runbook** or **verify**. Status is Open until decided, then
Decided, Done or Accepted.

| ID | Severity | Type | Gap | Proposed fix | Scenarios | Status |
| --- | --- | --- | --- | --- | --- | --- |
| G-01 | High | code | <what is missing> | <the fix, mechanism or runbook> | S1, S3 | Open |

## 10. Suggested first fixes

The changes that remove the most risk for the least effort, in order:

1. **<Name> (G-nn).** <Why it is first.>

## 11. Unverified assumptions

These cannot be confirmed from this repository and are **not** treated as controls:

| Item | Why it matters | How to verify |
| --- | --- | --- |
| <assumption> | <which scenario depends on it> | <exact check> |

## 12. Testing the answers

A plan is not an answer until it has been exercised in a non-production environment. Proposed tests:

| Test | Proves | Pass criterion |
| --- | --- | --- |
| <action in a test environment> | <scenario or gap> | <observable result, before and after the fix where relevant> |

## 13. Maintenance

Review this document when any of the following changes: <the files and settings that would invalidate it>. Every gap
closed should be removed from the register and the scenario text updated with the new answer status. Update the review
date at the top when the claims have been re-checked against source.
```

## Rules the checker enforces

- One H1, first in the file; the top blockquote has the three bold labels and an ISO review date.
- Exactly the 13 H2 headings, numbered `N. Title`, in order.
- The table columns in sections 2, 3, 4, 7, 9, 11 and 12 match the columns above, with at least one row each.
- Section 2 has a mermaid block; section 5 and 10 and 8 are numbered lists; section 6 has `### 6.n` subsections.
- Every scenario has the status line and all labels in order (the last one is exempt from labels); index and sections
  agree; scenarios run S0, S1, ... without gaps.
- Gap IDs are unique, use valid severity, type and status values, and reference real scenarios. Every gap appears in
  some scenario's `Gaps` line and every `G-nn` in the text exists in the register. Each item in section 10 names a gap.
- Every `blocked` step in section 8 names a gap.
- Anchor links point at real headings.
