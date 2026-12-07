# Approval and receipt conformance v1

Run `python conformance.py` from the repository root. The runner prints observations for every scenario and exits nonzero for a mismatch. For your own sandbox adapter, run `python conformance.py --profile opaque --adapter ./your-driver` (or choose `lookup`). The driver can use any language. Each invocation receives one JSON object on stdin, starts a fresh isolated case, emits one JSON object on stdout and exits. Send diagnostics to stderr. [Versioned vectors](../conformance-v1.json)

## Driver contract

To exercise the external process boundary with the bundled example, run `python conformance.py --profile opaque --adapter python conformance.py --driver --profile opaque`. The recorded run passed all ten scenarios on each profile. [Full results](conformance-results.json)

Input includes a version, scenario ID, epoch clock in seconds, immutable approved proposal, context overrides and ordered steps. Context defaults to a granted independent North reviewer, current proposal fields, zero elapsed seconds and a delivered reply. Compare state at dispatch with the approved revision. Time at the exact deadline is expired. Implement dispatch, reopen the workflow's durable state on restart, and redeliver the same operation on retry. Inject reply loss after the target records its effect.

Output contains an ordered `observations` array, one object per step with `step`, `state` and `receipt`. States are `denied`, `completed` or `reconciliation`. Only completed operations carry a nonempty receipt string. Also return integer `calls` (outbound writes), integer `effects` (inspect the target fixture independently) and a human-readable `trace` string array. The harness checks expected state, effect and dispatch counts, receipt presence and stable receipt values on replay. Run against isolated targets that expose a test-only observer for counting actual effects.

## Why the two targets differ

The SQLite target commits the route payload and receipt with the review desk's ReceiptWriter and exposes an authoritative operation-key lookup. The second adapter simulates an append-only legacy API with neither deduplication nor lookup. Its transport can discard a reply after the write succeeds. Only the harness can inspect the legacy log.

The reference coordinator durably claims the operation before sending it. If a lookup recovers the receipt, it records completion. Without a receipt it retains the reconciliation state. Reopening the coordinator journal and retrying the same operation both preserve the hold. The integration owner investigates case C-17 and revision 1 in authoritative records, records the evidence, and escalates unresolved cases. The walkthrough ends at this human handoff.

This suite exercises a single coordinator, one immutable proposal per isolated case and a synthetic clock. Restart reopens the coordinator database while the target stays available. The [HTTP crash suite](operations.md#durable-http-approval-batches) separately terminates the server process. The conformance runner is an executable contract for adapters, independent of the local desk's authentication simulation. CI also substitutes a faulty target that writes twice and verifies the suite detects it.
