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

The [fleet map](https://manishklach.github.io/enterprise-ai-implementation-playbook/fleet.html) explores a separate capacity target of eight isolated cells with 512 concurrent task slots each. Each cell reserves 32 slots for orchestration, 64 for evidence, 192 for engineering, 96 for verification, 48 for operations and 80 for integration. These allocations are hypotheses to tune with queue age and observed service times. The 20,000-task/day example above has a much smaller estimated concurrency requirement.

Losing a cell removes 512 slots and leaves 3,584. Keep recoverable task state in a durable ledger. Reassign work only to cells permitted to handle the tenant’s data. When no eligible capacity remains, queue the case and surface the delay. Validate failover, model quotas, connector limits, reviewer backlog and cost per correct completion before treating slot counts as usable throughput.

### Measuring sustained throughput

Replay the same labeled case mix at 1× and 100× arrivals. Report hardware, duration, arrivals, correctly completed cases/hour, incorrect actions that passed, queue depth, p95 completion latency, reviewer minutes and fully loaded cost per correct completion. Include failed and retried work in cost. Record simulated inference and review times separately. Exercise a bulk import, mid-case revocation, overnight approval and lost acknowledgement. Publish observed results and the first saturated resource before making a capacity claim. The table above is an estimate; the distributed benchmark is future work.
