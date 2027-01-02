# Method: finding the trust anchors and proving the claims

Contents: [Discovery](#discovery) | [Per-item questions](#per-item-questions) | [Evidence discipline](#evidence-discipline)
| [Choosing scenarios](#choosing-scenarios) | [Gap types](#gap-types) | [Safe commands](#safe-commands)

## Discovery

Find every place the product makes a trust decision. Search the repository, most specific first.

| Look for | Where | Why |
| --- | --- | --- |
| Key stores and their access | Terraform, Bicep, ARM, Helm, Kubernetes manifests, cloud console exports: vault resources, role assignments, access policies, network rules, diagnostic settings | Gives the inventory and the "usable by" column |
| Signing and verification code | Search for `Sign`, `Verify`, `ECDsa`, `HMAC`, `JWT`, `TokenValidationParameters`, `x509`, `crypto` | Shows what the verifier checks and which keys it trusts |
| Where trusted keys come from | Pinned in a binary, delivered at enrolment, read at startup, reloaded on a timer | Decides whether rotation and revocation are possible |
| Authentication middleware and auth attributes | API entry points, filters, gateway config | Shows which credential opens which endpoint |
| Delivery and update channels | Update feeds, config blobs, message queues, webhooks | A signing key is only dangerous with a delivery path |
| CI/CD identities | Pipeline YAML, service connections, managed identities, variable groups, app registration owners | Frequently the strongest identity in the estate |
| Device or client credentials | Enrolment, key storage (TPM, Keystore, DPAPI, files), revocation endpoints | Defines the single-device scenarios |
| Existing decisions | ADRs, threat models, runbooks, rotation guides, previous security reviews | Mark as Doc until the code is read |
| Logging and alerting | Diagnostic settings, alert rules, audit tables | Fills "Detection today" |

Record each item once in the inventory (section 3) with the identities that can reach it. Do not list identities from
memory: read the role assignments.

## Per-item questions

Ask these of every key, secret and identity. The answers fill the scenario labels.

1. What does holding it let someone do, and to whom? (Exposure, Attacker capability)
2. What else must the attacker have? A delivery path, a second credential, network reach, a writable store. (What limits
   the attacker)
3. What would notice it? Be specific: a named alert, a log query, or "none". (Detection today)
4. What can an operator do in the first hour with no code change? What needs a release or a fleet update? What is
   impossible? (Recovery today, Interim runbook)
5. How does rotation work, and has it ever been run? A rotation with no tested path is a gap. (Inventory, Testing)
6. Is it reachable by more identities than need it? (Cross-cutting findings)
7. Is it exportable, or can it only be used? Non-exportable keys change what "leak" means.

## Evidence discipline

- Use Code only for what you read in a file, and name the file. Quote a line number when it is a configuration value.
- Use Doc for what an ADR or comment says. A comment in code is Doc until the behaviour is checked; comments go stale.
- Use Inferred when you reasoned across files without reading the decisive one. Say what would settle it.
- Use Unknown for anything outside the repository (platform Terraform, overlays, portal settings, group membership).
- Put every claim that depends on Unknown or outside-repo state in section 11, with the exact check.
- When a document and the code disagree, record it as a gap of type verify (for example an ADR that names a different
  vault from the one the Terraform creates).
- When a cloud built-in role matters, check its definition with the provider CLI rather than recalling it.
- Never claim a control holds because it is described. A control holds only when code or infrastructure enforces it.

## Choosing scenarios

S0 is always the whole primary store read, because it combines every secret and shows the cross-cutting damage.

Then add one scenario for each of the following that exists in the product:

- each signing key or token-issuing secret, split by "signing access abused" and "key bytes leak" when the key is
  non-exportable
- each long-lived machine credential (pipeline identity, service principal secret, shared API key)
- each workload that holds a privileged identity (API, signer, workers)
- each delivery channel that carries trusted content (update feed, config blobs, webhooks)
- the destruction or malicious rotation of a key (availability)
- a single client or device, and a single stolen client key
- third-party credentials

Merge scenarios whose answers are identical. Keep low-impact secrets in one table inside one scenario rather than one
scenario each. End with `Not yet assessed` listing everything you saw but did not read.

Order the scenario index by severity within reason, but keep S0 first and `Not yet assessed` last.

## Gap types

| Type | Use for |
| --- | --- |
| code | A change to application or agent code, including a new safety mechanism |
| infra | A change to infrastructure, roles, network rules or pipelines |
| runbook | A documented human procedure that does not exist or has never been rehearsed |
| verify | A fact that must be confirmed before the severity is known, or a document that disagrees with the code |

Write the proposed fix as the smallest change that closes the gap, or the procedure to write. When the right answer is
to accept the risk, leave the type as it is and set the status to Accepted once the owner decides.

## Safe commands

Investigation is read-only. Allowed, when the user is already signed in:

- reading files, searching, running the bundled checker
- listing role definitions and role assignments, key and secret names, diagnostic settings (metadata only)

Never:

- print, copy or log a secret value, a key, a token or a connection string; refer to items by name
- read secret values from a vault, even to confirm they exist; list names instead
- change infrastructure, rotate anything, disable anything or send real traffic to test a control
- run the tests in section 12; propose them only
