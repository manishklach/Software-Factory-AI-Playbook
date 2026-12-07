# Operating the enterprise workflow

## From brief to business action

| Handoff | Owner and authority | Evidence for the next owner |
| --- | --- | --- |
| Brief | Business owner defines the eligible case, target outcome, constraints and manual fallback | Signed-off decision table and success measure |
| Assign | Coordinator creates a case and assigns bounded tasks | Case ID, tenant, owner, deadline and retry budget |
| Propose | Worker retrieves permitted evidence and drafts a destination | Case and source versions, source locator, destination and proposer |
| Verify | Checker applies deterministic evidence, scope and freshness rules | Per-check result and reason for any block |
| Decide | Independent reviewer approves, rejects or returns the exact revision | Reviewed revision, identity and reason |
| Execute | Connector submits the approved intent and reconciles uncertain outcomes | Stable operation key, target receipt and final case state |

At design time, identify what each role may do and enforce its scope at the operation boundary. Use separate credentials for downstream reads and writes. Keep sensitive source text out of fleet-wide telemetry. Each handoff needs an owner even when a single application implements several roles.

## Walk through C-17

1. Start the desktop server with `python web_demo.py --db review-desk.sqlite`. Propose a route for C-17 and switch to North reviewer. The proposal cites GUIDE-N v3.
2. Choose **Simulate source update**, then **Approve action**. Inspect Decision history for the old reference, updated version and blocked approval. The queue remains in intake with zero writes.
3. Switch to North operator and propose again. The proposal now cites v4. Stop the process, restart with the same database, and switch to North reviewer. Approve and inspect the receipt.
4. Stop and restart again. Confirm one mock write and the original receipt. Switch to South operator to see the restricted view. **Restart demo** intentionally resets this synthetic session.

The single-process local desk saves the case, proposal, versioned source data, history and mock receipts atomically in SQLite. The CLI remains an ephemeral baseline. The hosted Pages UI illustrates the same branches through pre-generated screens. Recovery across a real external system still needs an outbox, downstream lookup and reconciliation testing.

## Two operating loops

The fast loop resolves a case and records what justified each transition. The slower loop reviews recurring blocks, overrides and rework. For example, when stale evidence costs reviewers time, check freshness when opening the inbox and keep the execution-time check. Replay held-out cases and measure reviewer time plus incorrect writes before rolling out a change.

A passing check is an observation. Independently label outcomes to measure checker errors. In a simple value model with one unit of benefit per correct completion and three units of cost per incorrect completion, break-even correctness is 75%. The model assumes equal stakes within each outcome class. For a pilot, report severe errors separately, and measure cost per correct completion alongside first-pass rate. Scale only when the owner accepts quality, downstream capacity and economics.

The software-factory analogy comes from the supplied field notes. Their roster and numerical heuristics are illustrative. Lauren Tan's talk describes enforceable software boundaries, repeatable runtime checks and tracking user-visible outcomes. [Official talk and chapter notes](https://ai.engineer/talks/O_zcc6Xl12g-all-code-is-slop-except-mine)

## Durable HTTP approval batches

A browser uses desk 1 by default. The loopback load client selects independent desk IDs with the synthetic X-Demo-Desk header. A lock serializes mutations within each desk while independent desks can queue writes together. After a successful commit the server publishes the new state and sends X-Demo-Receipt and X-Commit-Size headers. Repeating the last approved form with the same token returns the existing receipt. Reset or a later mutation invalidates that form. Desk IDs simulate workspaces and provide no authentication. This implementation assumes one server process per database.

Each run prepares 228 independent synthetic desks over HTTP (propose, then switch to reviewer). Timing starts after setup. Every 400 ms the client schedules six approvals 25 ms apart and a 32-request burst at +200 ms, for six cycles. Up to 32 client threads use fresh loopback TCP connections. The timer stops after the HTTP 303 receipt response is read. Every transaction uses WAL with FULL synchronization. After the run, the harness checks each receipt key and value, routed case, mock receipt count and database integrity. Throughput includes idle gaps. The flush deadline limits intentional batch formation; scheduling, backlog, commit and transport all contribute to ACK latency.

The local Python review desk now commits workflow state and approval receipts together. Its writer groups up to 64 pending mutations and waits up to 1 ms from the oldest enqueue to fill a batch. On one host, three mixed HTTP runs delivered 100.9 approvals/s (median), with scheduled-arrival-to-client-ACK p95 of 44.85 ms for spaced arrivals and 57.60 ms for bursts. Across 684 approvals, 600 shared a transaction; the largest observed group was 19. The earlier receipt-only benchmark excludes HTTP, state serialization and client scheduling.

In the post-commit kill, the client had observed 12 acknowledgements and SQLite recovered 16 receipts. Resending all 40 original approval requests after restarting the service produced exactly 40 logical receipts. All three kill points preserved acknowledged receipts and produced zero duplicates. The harness kills the whole server before commit, after commit before notification, and after writing an HTTP acknowledgement during a burst. Recovery checks use the same database and original form tokens, including requests whose delivery was uncertain. Process crashes use a mock downstream and a live parent client. Host power loss and external-system atomicity require separate tests.

[Harness](../workflow_load.py) · [All trials](workflow-load-results.json)
