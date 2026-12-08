# Choosing agents by task and authority

Start with the smallest useful delegation. Write down a trigger, one job, permitted inputs, output contract, stopping condition and accountable human. A single worker can perform several tasks under distinct scopes. Add a separate worker when independent verification, different privileges, specialized evaluation or workload isolation warrants it.

## Example roster

Grok Bot is a real product that xAI describes as working across applications. The assignment below is a proposed deployment. **Muse, Dot and Duet are illustrative role names here**; their names alone do not identify a particular vendor product. These examples are patterns a client could implement. The repository provides a synthetic review desk and adapter suite. [Grok Bot product overview](https://x.ai/news/introducing-grok-bot)

| Role | Trigger, permitted work and output | Authority and failure owner | Evaluate before expanding |
| --- | --- | --- | --- |
| Grok Bot as an operations assistant | A backlog review is due. Read scoped work items, cluster related blockers and prepare a linked handoff brief. | Read-only connector identity. Operations lead decides which tickets to change. Missing source becomes an open question. | Verify every reported blocker against a ticket. Count operator corrections and review minutes. |
| Muse, a drafting agent | An approved brief arrives. Draft a response or release note from approved source material and attach supporting citations. | Draft storage only. A communications owner approves external delivery. | Score factual support, edited sentences, review effort and publication errors. |
| Dot, an analyst agent | A service lead asks which queue is slowing down. Query approved aggregate views and return the date range, denominator and reproducible calculation. | Read-only analytics role with tenant and row restrictions. Finance owns benefit attribution. | Reconcile totals to the source, test restricted segments, and measure analyst time saved. |
| Duet, a reviewer copilot | A human opens a pending decision. Present the proposed action, source changes and unresolved questions together. | Reads the current review package. Human identity supplies approval. Conflicting evidence returns to the process owner. | Test that misleading confidence, stale evidence and missing fields remain visible. |
| Document intake agent | A PDF or export arrives. Extract typed fields with page or row locations. Quarantine illegible or inconsistent records. | Write staging data only. Data steward resolves quarantined inputs. | Field accuracy by document type, abstention on poor scans and downstream rework. |
| Policy retrieval agent | A case needs guidance. Retrieve authorized passages and return IDs, versions and exact quotes. | Scope retrieval before ranking. Recheck grants on citation opens. | Cross-tenant isolation, citation correctness, revocation and correct abstention. |
| Triage agent | A labeled case enters a queue. Suggest a destination from an allowlist, with rationale and evidence. | Proposes a route. Reviewer and connector own approval and execution. | First-transfer correctness, return rate and handling minutes per correct completion. |
| Engineering agent | An approved workflow change has acceptance cases. Implement a bounded change in an isolated branch and attach test evidence. | Repository scope and test credentials. Independent reviewer controls release. | Escaped defects, change lead time, rollback frequency and runtime evidence. |
| QA agent | A change candidate is ready. Generate edge cases and exercise the deployed preview. | Can report failures and request changes. Deterministic tests enforce release invariants. | Seed a known defect and verify detection. Track false alarms and missed regressions. |
| Reconciliation assistant | A write times out after dispatch. Collect authorized target history and summarize evidence for the assigned operator. | Read access only. A missing authoritative record leaves the case on hold. | Number of duplicate effects, unsupported success claims and time to resolve ambiguity. |

## Compose roles around a single business outcome

For a service transfer, an intake worker extracts the request and a policy worker finds the permitted passage. Triage proposes a destination. Duet presents the evidence to the reviewer. A deterministic connector executes the approved revision. Dot later aggregates correct completions and rework. Muse becomes useful only if somebody needs a drafted communication. Each additional model call adds cost, latency and another output to verify.

For a different industry, preserve the handoff contract and change the evidence and owner. A distributor can compare a shortage report to warehouse records and propose replenishment for a buyer. A field-service team can extract asset IDs from technician notes and propose a service queue. A software team can turn a recurring customer issue into a regression test and a reviewed release. In each case, identify the authoritative record, the single permitted action, the qualified reviewer and the outcome that closes work.

## Qualify a vendor or an internal implementation

Ask the supplier or internal team to demonstrate account scoping, delegated identity, tool restrictions, configurable retention, exportable traces, failure semantics, version pinning and deployment boundaries in the intended environment. Record unsupported capabilities and choose a smaller scope where necessary. A product demonstration with broad sandbox credentials provides limited evidence about a customer's segregated production tenancy.

Run identical fixtures through candidate implementations. Compare correctly completed cases, unsupported answers, high-severity failures, operator effort and total cost per correct completion. Include at least one case that should abstain, one revoked grant and one ambiguous downstream result. Keep portable evidence and action schemas so a model or vendor change can be evaluated against the same workflow. [Permission matrix](../templates/permissions.md) · [Conformance suite](conformance.md)
