# Method: finding the trust anchors and proving the claims

Contents: [Discovery](#discovery) | [Per-item questions](#per-item-questions) | [Evidence discipline](#evidence-discipline)
| [Choosing scenarios](#choosing-scenarios) | [Gap types](#gap-types) | [Safe commands](#safe-commands)

The method applies to any stack: cloud, on-premises, container platform, desktop or mobile client. Use the vocabulary of
the repository in front of you; the questions below do not change.

## Discovery

Find every place the product makes a trust decision. Search the repository, most specific first.

| Look for | Where | Why |
| --- | --- | --- |
| Where secrets and keys are stored and who can reach them | Infrastructure as code (Terraform, Bicep, CloudFormation, Pulumi, Helm, Kubernetes manifests), secret and key services (Key Vault, KMS, Secrets Manager, Secret Manager, HashiCorp Vault), `.env` and config files, CI secret stores | Gives the inventory and the "usable by" column |
| Who can reach them | Role assignments, IAM policies, access policies, RBAC bindings, group membership, service accounts, workload identities, network rules | The "usable by today" answer must come from these, not from memory |
| Signing, verification and token code | Search for `sign`, `verify`, `HMAC`, `JWT`, `token`, `certificate`, `crypto`, `session`, `password`, `api key` | Shows what the verifying side checks and which keys it trusts |
| Where trusted keys come from | Compiled into a binary, delivered at enrolment, read at startup, reloaded on a timer, fetched from an identity provider | Decides whether rotation and revocation are possible |
| Authentication and authorisation entry points | Middleware, filters, gateway and proxy config, identity provider config, route attributes | Shows which credential opens which endpoint |
| Channels that carry trusted content | Update or release feeds, configuration blobs, message queues, webhooks, package registries, container registries | A stolen key is only dangerous with a path to use it |
| CI/CD and deployment identities | Pipeline definitions, service connections, OIDC federation, deploy keys, app registration owners, variable groups | Frequently the strongest identity in the estate |
| Client or device credentials | Enrolment, key storage (TPM, Keystore, Keychain, DPAPI, files), session storage, revocation endpoints | Defines the single-client scenarios |
| Third-party credentials | Payment, email, analytics, support, feature-flag and observability keys | Usually lower impact, but often widely readable |
| Existing decisions | ADRs, threat models, runbooks, rotation guides, earlier security reviews | Mark as Doc until the code is read |
| Logging and alerting | Diagnostic settings, audit logs, alert rules, SIEM forwarding | Fills "Detection today" |

Record each item once in the inventory (section 3) with every identity that can reach it.

## Per-item questions

Ask these of every key, secret and identity. The answers fill the scenario labels.

1. What does holding it let someone do, and to whom? (Exposure, Attacker capability)
2. What else must the attacker have? A delivery path, a second credential, network reach, a writable store. (What limits
   the attacker)
3. What would notice it? Be specific: a named alert, a log query, or "none". (Detection today)
4. What can an operator do in the first hour with no code change? What needs a release or a rollout to every client?
   What is impossible? (Recovery today, Interim runbook)
5. How does rotation work, and has it ever been run? A rotation with no tested path is a gap. (Inventory, Testing)
6. Is it reachable by more identities than need it? (Cross-cutting findings)
7. Is it exportable, or can it only be used? Non-exportable keys change what "leak" means.

## Evidence discipline

- Use Code only for what you read in a file, and name the file. Quote a line number when it is a configuration value.
- Use Doc for what an ADR or comment says. A comment in code is Doc until the behaviour is checked; comments go stale.
- Use Inferred when you reasoned across files without reading the decisive one. Say what would settle it.
- Use Unknown for anything outside the repository (platform or shared infrastructure repositories, deployment overlays,
  portal settings, group membership).
- Put every claim that depends on Unknown or outside-repository state in section 11, with the exact check.
- When a document and the code disagree, record it as a gap of type verify (for example an ADR that names a different
  store from the one the infrastructure code creates).
- When a built-in role or policy matters, check its definition with the provider's CLI rather than recalling it.
- Never claim a control holds because it is described. A control holds only when code or infrastructure enforces it.

## Choosing scenarios

S0 is always the whole primary store read (the main vault, key store or secret store), because it combines every secret
and shows the cross-cutting damage.

Then add one scenario for each of the following that exists in the product:

- each signing key or token-issuing secret, split into "signing access abused" and "key material leaks" when the key is
  non-exportable
- each long-lived machine credential (pipeline identity, service principal secret, shared API key)
- each workload that holds a privileged identity (services, workers, jobs)
- each channel that carries trusted content (update feed, config store, webhook, registry)
- the destruction or malicious rotation of a key (availability)
- a single client, device or user session compromised, and a single stolen client key
- third-party credentials

Merge scenarios whose answers are identical. Keep low-impact secrets in one table inside one scenario rather than one
scenario each. End with `Not yet assessed` listing everything you saw but did not read.

Order scenarios by severity within reason, but keep S0 first and `Not yet assessed` last.

## Gap types

| Type | Use for |
| --- | --- |
| code | A change to application, service or client code, including a new safety mechanism |
| infra | A change to infrastructure, roles, network rules or pipelines |
| runbook | A documented human procedure that does not exist or has never been rehearsed |
| verify | A fact that must be confirmed before the severity is known, or a document that disagrees with the code |

Write the proposed fix as the smallest change that closes the gap, or the procedure to write. When the owner decides to
live with a risk, set the status to Accepted.

## Safe commands

Investigation is read-only. Allowed, using the user's existing sign-in:

- reading files, searching, running the bundled checker
- provider CLI queries for metadata only: role definitions and assignments, key and secret names, diagnostic settings.
  Ask first if unsure what a command will touch.

Never:

- print, copy or log a secret value, key, token or connection string; refer to items by name
- read secret values, even to confirm they exist; list names instead
- change infrastructure, rotate anything, disable anything or send real traffic to test a control
- run the tests in section 12; propose them only
