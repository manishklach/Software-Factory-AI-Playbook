# From one review desk to 100× workflow volume

The runnable local desk demonstrates a single case, SQLite persistence, simulated identities and a mock target. These reference architectures describe how to deploy a customer pilot and what to measure before adding capacity. The unit of scale is specialist task executions per business day.

## SME deployment

```mermaid
flowchart TD
  A["Ticket queue or employee portal"] --> B["Authenticate requester and create case"]
  B --> C["Workflow coordinator and timers"]
  C <--> D[("Case ledger and durable write intents")]
  C --> E["Bounded task queue"]
  E --> F["Shared worker pool"]
  F --> G["Delegated read gateway"]
  G --> H["Permitted source records and passages"]
  H --> I["Proposal with versioned citations"]
  I --> J{"Evidence and action checks pass?"}
  J -->|No| K["Manual work queue"]
  J -->|Yes| L["Independent reviewer"]
  L -->|Approve exact revision| M["Version and permission check"]
  M --> N["Connector with stable operation key"]
  N --> O["Target receipt or reconciliation task"]
  O --> D
```

Start with one workflow owner, one authoritative source and one reversible write. Release the worker while the case awaits review. Persist the outbound operation key before dispatch. On a lost acknowledgement, query target history before retrying. Where the target has neither deduplication nor reliable lookup, route the uncertain case to an operator.

## Large enterprise deployment

```mermaid
flowchart TD
  A["Portals, service desks and batch events"] --> B["Identity, deduplication and tenant routing"]
  B --> C["Regional cell A"]
  B --> D["Regional cell B"]
  P["Versioned policies, workflows and evaluation sets"] --> C
  P --> D
  C --> E["Cell-local coordinator and case ledger"]
  E --> F["Priority queues with tenant quotas"]
  F --> G["Retrieval, analysis and drafting pools"]
  G --> H["Scoped source gateway and approved inference endpoint"]
  H --> I["Evidence checks, reviewer inbox and deadlines"]
  I --> J["Durable write intent and per-target rate limits"]
  J --> K["Connector receipts and reconciliation"]
  K --> E
  E --> L["Redacted quality, cost and latency metrics"]
```

Cell B repeats the execution path expanded for A. Choose cell boundaries for residency, credential isolation and failure containment. Assign budgets for fan-out, retries and spend per case. Reserve interactive capacity during bulk imports. Scale workers, reviewer capacity and downstream limits independently.

## Sizing worksheet

| Assumption or estimate | SME | Enterprise |
| --- | ---: | ---: |
| Cases per eight-hour arrival window | 50 | 5,000 |
| Tasks per case | 4 | 4 |
| Tasks per day | 200 | 20,000 |
| Peak arrivals per second at 4× the mean | 0.028 | 2.78 |
| Worker slots at 30 occupied seconds/task and 70% utilization | 2 | 120 |
| Reviews/day at 10% reviewed | 5 | 500 |
| Reviewer-hours/day at three minutes/review | 0.25 | 25 |

Use unrounded inputs: slots = ceiling(tasks/day ÷ 28,800 × peak factor × occupied seconds ÷ utilization). This estimates concurrent in-flight tasks. At 100% review the enterprise case needs 250 reviewer-hours/day. Validate the assumptions with traces from the chosen workflow.

## Benchmark protocol

### Fleet expansion scenario

The [fleet map](https://manishklach.github.io/Software-Factory-AI-Playbook/fleet.html) explores a separate capacity target of eight isolated cells with 512 concurrent task slots each. Each cell reserves 32 slots for orchestration, 64 for evidence, 192 for engineering, 96 for verification, 48 for operations and 80 for integration. These allocations are hypotheses to tune with queue age and observed service times. The 20,000-task/day example above has a much smaller estimated concurrency requirement.

Losing a cell removes 512 slots and leaves 3,584. Keep recoverable task state in a durable ledger. Reassign work only to cells permitted to handle the tenant’s data. When no eligible capacity remains, queue the case and surface the delay. Validate failover, model quotas, connector limits, reviewer backlog and cost per correct completion before treating slot counts as usable throughput.

### Measuring sustained throughput

Replay the same labeled case mix at 1× and 100× arrivals. Report hardware, duration, arrivals, correctly completed cases/hour, incorrect actions that passed, queue depth, p95 completion latency, reviewer minutes and fully loaded cost per correct completion. Include failed and retried work in cost. Record simulated inference and review times separately. Exercise a bulk import, mid-case revocation, overnight approval and lost acknowledgement. Publish observed results and the first saturated resource before making a capacity claim. The table above is an estimate; the distributed benchmark is future work.

## Single-host receipt benchmark

Each trial processed 4,096 distinct synthetic cases on one AMD Ryzen 3 5300U host (8 logical CPUs). Worker limits ranged from 1 to 128. The proposed eight-cell fleet has 4,096 concurrent slots; this run measures a batch of 4,096 cases and does not establish that concurrency.

Three trials per setting, alternating sweep direction. Each column reports the median of its three trial statistics. The harness calls the real permission-filtered proposal and mock review operations with an immediate synthetic reviewer, checks the specialist route and one receipt, then inserts one uniquely keyed row per case into a fresh SQLite WAL database (FULL synchronization). A shared writer lock spans insert and commit. The control skips the ledger and its lock. Throughput includes task submission and draining. Worker p95 starts when a worker picks up the case and excludes executor backlog. No HTTP, LLM inference, external connector, human wait or distributed cells are in the timed path. Filesystem and synchronization settings affect reproduction.

| Worker limit | Receipt mode | Cases/s | Worker p95 (ms) | Mean writer wait (ms) | Mean write/commit (ms) |
| --- | --- | --- | --- | --- | --- |
| 1 | Durable | 352.8 | 3.105 | 0.001 | 2.728 |
| 8 | Durable | 341.7 | 42.93 | 20.485 | 2.801 |
| 32 | Durable | 350.8 | 176.759 | 88.039 | 2.742 |
| 128 | Durable | 342.0 | 725.951 | 365.18 | 2.803 |
| 32 | No ledger | 34775.2 | 0.016 | 0.0 | 0.0 |

At 32 workers, a single durable SQLite receipt writer sustained 350.8 verified cases/s. Removing receipt persistence in the diagnostic control raised throughput to 34,775.2 cases/s (99.1×). At 128 workers, mean time waiting for the writer was 365.18 ms versus 2.80 ms inside the write and commit. The serialized receipt path limited this workload. The control gives up durability and serves only to isolate its cost. The group-commit comparison below measures that tradeoff. A distributed validation also needs model quotas, external connector latency, tenant skew and failover.

Run `python benchmark.py` from the repo root to emit JSON. [Recorded trials](benchmark-results.json)

## Group commit and acknowledgement recovery

On one host, the current lock-per-case writer delivered **352 cases/s**. A dedicated writer committing 16 receipts at once delivered **4,847 cases/s**. Batches of 64 reached **13,621 cases/s** (38.7× the current writer). The matched dedicated-writer control with one receipt per transaction reached **410 cases/s**. Grouping 64 receipts reduced transactions per 4,096 cases from 4,096 to 64.

Medians of three trials per setting, with 32 producer threads, a fresh SQLite WAL database and FULL synchronization. The batch harness drains a ready backlog through one writer. It measures steady bulk throughput including preparation and drain. The arrival benchmark below measures sparse traffic and fill time. External actions, machine power loss and distributed failover need separate tests. Responses can repeat on retry; uniqueness applies to the logical receipt per case.

The original baseline calls the earlier benchmark unchanged. The dedicated writer receives ordered results from the same proposal and review functions, inserts each group in one transaction, and reads back the stored values to reject conflicting key reuse. Compare its batch sizes to isolate grouping from the change in writer topology. Transaction p95 in the raw file includes conflict verification and commit, and excludes batch formation. The live desk remains a single-case demo.

The parent killed the writer at three boundaries in separate 256-case runs. Before commit, 128 observed acknowledgements and 128 ledger rows survived. After commit but before acknowledgement, 128 acknowledgements and 144 rows survived. Halfway through acknowledging that batch, 136 acknowledgements and 144 rows survived. Replaying all 256 requests after each restart returned the original receipts and left exactly 256 logical receipts each time. The controller observes ACKs over a pipe, waits for a deterministic checkpoint, terminates the process without cleanup, then opens the same file and checks integrity and exact receipt values. A new writer process retries acknowledged, ambiguous and previously unsubmitted cases. The parent remains alive throughout.

[Benchmark source](../batch_benchmark.py) · [Raw trials and recovery counts](batch-results.json)

## Sparse and bursty arrivals

Use a cap of 64 receipts and a 1 ms maximum fill wait for this workload. It delivered 40.4 acknowledgements/s at 5.10 ms p95 under sparse arrivals, and 824.6/s at 7.17 ms p95 during the burst replay. We kept configurations within 2% of the best observed throughput in both profiles, then chose the lowest worse-of-two p95. This choice is specific to these arrival rates and this host.

| Batch cap | Fill wait (ms) | Sparse ACK/s | Sparse p95 (ms) | Bursty ACK/s | Bursty p95 (ms) |
| --- | --- | --- | --- | --- | --- |
| 1 | 0 | 40.4 | 4.20 | 401.9 | 1849.11 |
| 16 | 1 | 40.4 | 4.57 | 817.7 | 19.91 |
| 16 | 5 | 40.3 | 9.14 | 820.3 | 19.98 |
| 16 | 20 | 40.0 | 24.09 | 817.7 | 20.13 |
| 64 | 1 | 40.4 | 5.10 | 824.6 | 7.17 |
| 64 | 5 | 40.3 | 9.01 | 824.2 | 10.68 |
| 64 | 20 | 40.0 | 24.00 | 817.7 | 23.28 |

Medians of three trials per setting. Sparse traffic releases one receipt every 25 ms. Bursty traffic releases 97 simultaneously every 125 ms. ACK latency includes scheduling delay, backlog, batch fill and durable commit.

The writer uses the same WAL/FULL SQLite connection, idempotent inserts and receipt checks as the crash-tested batch benchmark. Each trial starts with a new database and preconstructed unique receipts. The harness releases work on a monotonic schedule independent of earlier acknowledgements. The writer flushes when full or when the oldest pending receipt reaches its fill deadline. A busy writer can miss that deadline. The final partial batch uses the same timer. One timestamp immediately after the commit returns applies to every receipt in that transaction. Each run reports nearest-rank p95 and total verified receipts divided by elapsed time from first scheduled arrival to final acknowledgement. Every recovered key/value is compared with its input after the timed loop.

Each sparse trial has 80 receipts, each burst trial 1,552. The order of configurations is shuffled with fixed seeds across 42 trials. These are finite, arrival-limited replays. Whole-run ACK/s includes the gaps between bursts and differs from saturated bulk throughput. Measurements cover the receipt stage on one host and exclude preparation, network response delivery, model calls and human review. Small timing differences across runs are expected.

Run `python arrival_benchmark.py --output results.json`. [Source](../arrival_benchmark.py) · [Raw trials](arrival-results.json)
