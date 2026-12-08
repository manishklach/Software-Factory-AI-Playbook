# Software Factory AI Playbook

## Start with a customer workflow

Use the [client delivery playbook](docs/client-delivery.md) to take an SME or enterprise from workflow discovery through a bounded pilot, an ROI decision and operational handover. The [worked engagement](docs/client-case.md) follows a service director's routing request through operator interviews, baseline measurement and a sponsor decision. Its business figures are illustrative.

Choose a role and its permissions in the [agent catalog](docs/agent-catalog.md), then use the [engagement brief](templates/engagement.md) to agree on the work, acceptance evidence and owner. The technical demos below supply working examples for those conversations.

**[Trace a lost acknowledgement](https://manishklach.github.io/Software-Factory-AI-Playbook/conformance.html)** · Follow the same approved change through two adapters. SQLite can recover its receipt by operation key. The legacy target commits the change and loses the reply. With no lookup or deduplication, the coordinator stops for reconciliation. Restart and retry show one dispatch and one observed effect.

Run `python conformance.py` to check the bundled adapters, or plug a sandbox driver into the versioned JSON contract. The suite covers independent approval, grant, expiry, source and target changes, repeat delivery and uncertain outcomes. [Driver protocol and reproduction](docs/conformance.md) · [Test vectors](conformance-v1.json)

**[Follow a request from brief to release](https://manishklach.github.io/Software-Factory-AI-Playbook/factory.html)** · SF-17 asks for a 15-minute approval window on case C-17. The interactive walkthrough simulates the delivery process. The local Python runtime enforces the resulting rule.

| Stage | What you follow |
| --- | --- |
| Brief | Turn an operator's delayed approval into a deadline and two observable acceptance cases. |
| Agent tasks | Assign the decision operation to a runtime agent and boundary/retry coverage to an independent verifier. |
| QA | Inspect the expected zero-write expiry and single-receipt retry. Open the executable tests and deployment checks. |
| Human approval | Review the candidate and approve its simulated release or return it to QA. |
| Release | Inspect the release record, then open the review desk to exercise the business workflow. |

### Ask a question with permission-aware RAG

Open the [workflow review desk](https://manishklach.github.io/Software-Factory-AI-Playbook/), find **Ask the knowledge base**, and ask “Where do specialist review requests go?” North operator sees GUIDE-N v3. Switch to South operator and ask again for GUIDE-S v2. South can read its own policy even though it cannot open North's C-17. Use the revocation scenario to see a reviewer lose access.

| Mode | Where it runs | What it returns |
| --- | --- | --- |
| Offline passage search (default) | Browser, with the synthetic passages available to the selected identity | The best keyword match and its versioned source. No model or API key needed. |
| Browser LLM · FLAN-T5 Small | Live Pages and local desk in modern browsers using CPU WebAssembly. No key, WebGPU, or built-in AI required. | First use downloads the runtime and quantized model. It generates a short answer from the retrieved passage. The demo displays it only if the answer occurs in that passage, alongside its citation. [Model card](https://huggingface.co/Xenova/flan-t5-small) |
| Server LLM (OpenAI) | Local Python desk with an API key and a Responses-compatible model | The question and permitted excerpts go to the provider for a fresh, stateless answer. |

For the server option install `python -m pip install "openai>=2,<3"`, configure `OPENAI_API_KEY` and `OPENAI_MODEL` in the server environment, and run `python web_demo.py`. Select **Server LLM (OpenAI)** when asking. Requests may incur provider charges. Offline mode keeps the original standard-library setup.

Tenant, group and read grants filter the tiny corpus before a model receives it. Both LLM paths validate the returned source ID and exact supporting sentence against permitted excerpts. Inspect that quote to judge whether it supports the generated interpretation. Answers are transient. Pages simulates identity through public fixture screens; the Python desk selects evidence server-side and shares one local presenter session. The token detects stale views. The 4,096-slot fleet remains a distributed design target. Single-host measurements appear below.

**Try mid-session revocation.** Propose routing, switch to North reviewer, then select **Simulate reviewer access revocation**. The citation and history disappear and the current reviewer loses approval access. Restart the demo to restore fixture grants. Pending local proposals expire after 15 minutes, including time spent offline. Older pending proposals without a deadline require a fresh proposal. Hosted Pages serves static walkthroughs; the Python tests exercise wall-clock expiry and authorized receipt recovery.

## Measured throughput and projected fleet capacity

Each trial processed 4,096 distinct synthetic cases on one AMD Ryzen 3 5300U host (8 logical CPUs). Worker limits ranged from 1 to 128. The proposed eight-cell fleet has 4,096 concurrent slots; this run measures a batch of 4,096 cases and does not establish that concurrency.

| Worker limit | Receipt mode | Cases/s | Worker p95 (ms) | Mean writer wait (ms) | Mean write/commit (ms) |
| --- | --- | --- | --- | --- | --- |
| 1 | Durable | 352.8 | 3.105 | 0.001 | 2.728 |
| 8 | Durable | 341.7 | 42.93 | 20.485 | 2.801 |
| 32 | Durable | 350.8 | 176.759 | 88.039 | 2.742 |
| 128 | Durable | 342.0 | 725.951 | 365.18 | 2.803 |
| 32 | No ledger | 34775.2 | 0.016 | 0.0 | 0.0 |

At 32 workers, a single durable SQLite receipt writer sustained 350.8 verified cases/s. Removing receipt persistence in the diagnostic control raised throughput to 34,775.2 cases/s (99.1×). At 128 workers, mean time waiting for the writer was 365.18 ms versus 2.80 ms inside the write and commit. The serialized receipt path limited this workload.

Reproduce from the repo root with `python benchmark.py` (Python standard library). [Method and interpretation](docs/architecture.md#single-host-receipt-benchmark) · [All 15 trial records and environment](docs/benchmark-results.json)

### Integrated workflow under mixed HTTP traffic

The local Python review desk now commits workflow state and approval receipts together. Its writer groups up to 64 pending mutations and waits up to 1 ms from the oldest enqueue to fill a batch. On one host, three mixed HTTP runs delivered 100.9 approvals/s (median), with scheduled-arrival-to-client-ACK p95 of 44.85 ms for spaced arrivals and 57.60 ms for bursts. Across 684 approvals, 600 shared a transaction; the largest observed group was 19. The earlier receipt-only benchmark excludes HTTP, state serialization and client scheduling.

In the post-commit kill, the client had observed 12 acknowledgements and SQLite recovered 16 receipts. Resending all 40 original approval requests after restarting the service produced exactly 40 logical receipts. All three kill points preserved acknowledged receipts and produced zero duplicates. Reproduce with `python workflow_load.py --output results.json`. [Method](docs/operations.md#durable-http-approval-batches) · [Raw results](docs/workflow-load-results.json)

### Sparse and bursty arrivals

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

Medians of three trials per setting. Sparse traffic releases one receipt every 25 ms. Bursty traffic releases 97 simultaneously every 125 ms. ACK latency includes scheduling delay, backlog, batch fill and durable commit. Reproduce with `python arrival_benchmark.py --output results.json`. [Method](docs/architecture.md#sparse-and-bursty-arrivals) · [42 raw trials](docs/arrival-results.json)

### Batched commits and crash recovery

On one host, the current lock-per-case writer delivered **352 cases/s**. A dedicated writer committing 16 receipts at once delivered **4,847 cases/s**. Batches of 64 reached **13,621 cases/s** (38.7× the current writer). The matched dedicated-writer control with one receipt per transaction reached **410 cases/s**. Grouping 64 receipts reduced transactions per 4,096 cases from 4,096 to 64.

The parent killed the writer at three boundaries in separate 256-case runs. Before commit, 128 observed acknowledgements and 128 ledger rows survived. After commit but before acknowledgement, 128 acknowledgements and 144 rows survived. Halfway through acknowledging that batch, 136 acknowledgements and 144 rows survived. Replaying all 256 requests after each restart returned the original receipts and left exactly 256 logical receipts each time.

Reproduce with `python batch_benchmark.py --output results.json`. [Method and limits](docs/architecture.md#group-commit-and-acknowledgement-recovery) · [Raw measurements](docs/batch-results.json)

[![Reference fleet architecture with eight cells and 4,096 concurrent agent slots](docs/fleet.png)](https://manishklach.github.io/Software-Factory-AI-Playbook/fleet.html)

[Explore the fleet layout](https://manishklach.github.io/Software-Factory-AI-Playbook/fleet.html) · [MIT License](LICENSE)

**[Try the live workflow demo](https://manishklach.github.io/Software-Factory-AI-Playbook/)** · No installation or sign-in required. Open the cited evidence, propose a route, switch to South operator to see tenant isolation, then switch to North reviewer to approve or reject. Approval reveals the projected ROI.

The hosted walkthrough serves interactive screens generated from the local Python demo and its public synthetic fixture. Identity switching simulates enterprise permissions. Each visitor navigates independently, and Restart demo returns to intake.

This playbook follows a software change from an operator's request through acceptance tests to a released enterprise AI workflow. The demo shows how that workflow handles a business case and estimates pilot ROI. Choose the industry, operator, and business outcome during discovery. Start with one decision that recurs often enough to evaluate. Keep the evidence contract, replay method, approval boundary, and handover procedure reusable across projects.

## How the demo works

Explore the [SME and 100× enterprise reference architectures](docs/architecture.md) for diagrams, staffing assumptions and the benchmark protocol. Follow the [C-17 operations walkthrough](docs/operations.md) to block a stale approval, recover a pending proposal after restart, and inspect its final receipt. The 100× figures are sizing targets.

Run `python web_demo.py` with Python 3.10+ and open the [local review desk](http://127.0.0.1:8000/). Follow case C-17 through the three diagrams below. All identities, documents, timings and costs come from the local demo.

### 1. Which evidence can the agent use?

```mermaid
flowchart TD
    UI["Review desk · selected identity"] --> Gate{"May this actor read case C-17?"}
    Gate -->|Different tenant or missing read grant| Deny["Deny case access"]
    Gate -->|Authorized| Filter["Filter documents by tenant and group"]
    Corpus["Fixture corpus · North, South, restricted"] --> Filter
    Filter --> Rank["Rank permitted passages by query term overlap"]
    Rank -->|No matching passage| Manual["Withhold recommendation"]
    Rank -->|North casework match| Cite["Show GUIDE-N v3 and its passage"]
    Cite --> Propose{"Actor and agent both have proposal scope?"}
    Propose -->|Yes| Draft["Bind case version, source version and destination"]
```

Switch to **South operator** to see the first boundary. Switch back to **North operator** and expand the citation to inspect the second. The North-only restricted passage also matches the query, but the operator lacks its group membership. The local implementation uses keyword retrieval and a deterministic extractive answer. [Retrieval code](workflow_demo.py) · [Synthetic source records](demo_fixture.json)

### 2. Who can change the downstream queue?

```mermaid
sequenceDiagram
    actor O as North operator
    participant UI as Review desk
    actor R as North reviewer
    participant Q as Mock queue
    O->>UI: Propose specialist routing for C-17 v1
    UI-->>O: Hold proposal citing GUIDE-N v3
    R->>UI: Inspect evidence and destination
    alt Reviewer rejects
        UI-->>R: Rejected, intake unchanged, zero writes
    else Reviewer approves
        UI->>Q: Submit bound proposal and reviewer identity
        Q->>Q: Check current case access, reviewer grant and independence
        alt Existing receipt for this proposal
            Q-->>UI: Return original receipt
        else Unexpired proposal, current evidence and matching case version
            Q->>Q: Route to specialist and increment case version
            Q-->>UI: Return ACK-1
        else Stale evidence or case version
            Q-->>UI: Block the write
        end
    end
```

The browser’s **Restart demo** control restores the initial case so you can present both decisions. The CLI retains receipts in memory. The local review desk persists them in SQLite. For an enterprise implementation, persist the approved revision and operation key before dispatch, then reconcile ambiguous acknowledgements against the system of record. [Approval template](templates/approval.md) · [Integration template](templates/integration.md)

### 3. How does the pilot estimate ROI?

```mermaid
flowchart TD
    Volume["600 eligible cases/month × 50% assisted"] --> Assisted["300 assisted cases/month"]
    Times["Mean touch time · 12 minutes baseline, 8 assisted"] --> Saved["4 minutes saved per assisted case"]
    Assisted --> Hours["20 hours released/month"]
    Saved --> Hours
    Hours --> Capacity["At 40/hour · 800 monthly capacity value"]
    Spend["Assumed avoided spend · 300/month"] --> Benefit["12-month cash benefit · 3,600"]
    Costs["1,200 setup + 12 × 100 operating cost"] --> Total["First-year cost · 2,400"]
    Benefit --> ROI["Cash ROI = (3,600 − 2,400) / 2,400 = 50%"]
    Total --> ROI
```

Approval reveals this fixture-based projection. The completed demo action establishes that the workflow ran. To substantiate ROI for a customer, measure assisted and baseline handling time including rework, record actual adoption and costs, and have the financial owner verify avoided spend. Capacity value stays separate from the cash ROI calculation. [Pilot measurement worksheet](templates/roi.md)

## Build your first portfolio project

Follow the [step-by-step enterprise implementation guide](IMPLEMENTATION.md) for secure RAG, delegated agent permissions, human approvals, system integrations and ROI. Each stage includes a copyable [workflow template](templates/) and an acceptance demonstration.

| Step | Work to do | Deliverable and exit check |
| --- | --- | --- |
| 1. Discover | Watch an operator handle a routine case and a difficult one. Capture the trigger, decision, source records, queue, and downstream owner. Measure touch time separately from waiting. | A one-page charter naming the eligible population, baseline, target, owner, and stop condition. Have an operator confirm it. |
| 2. Model the decision | List the evidence a reviewer needs, allowed outcomes, and fallback when evidence is missing or contradictory. Document who may read each source and approve each action. | A decision table and a small synthetic case set with expected outcomes, including abstention. |
| 3. Ship a baseline | Run the example below. Replace its policy with your workflow's evidence requirements. Add a labeled case before changing a decision rule. | A reproducible offline demo showing a supported recommendation, a missing input, and a human handoff. |
| 4. Add one AI capability | Choose a task such as extracting a field, retrieving a policy passage, or drafting an explanation. Require evidence references. Preserve the baseline as a fallback. | Compare against the baseline on held-out cases. Score correctness, unsupported claims, cost, and reviewer edits. |
| 5. Integrate safely | Connect one real source read-only. Apply the operator's permissions before retrieval. Define retention and deployment constraints with the owner. Require human approval bound to the specific action before enabling writes. | Demonstrate restricted access, stale evidence, duplicate requests, timeout recovery, and a trace from source to decision. |
| 6. Pilot and measure | Shadow live cases first. Agree on rollout and rollback thresholds. Compare assisted and unassisted handling on comparable work. | Report eligible volume, sample size, error severity, median touch time, operating cost, and rework. Distinguish measured savings from estimated capacity. |
| 7. Hand over and improve | Give the owner controls for versions, traces, replay, and rollback. Revisit recurring failures when data, policy, or models change. | An operator investigates a bad result and restores the prior version using the runbook. Publish a sanitized walkthrough. |

## Run the synthetic MVP

### End-to-end portfolio demo

**Browser walkthrough.** Run `python web_demo.py` and open [the local review desk](http://127.0.0.1:8000/). As North operator, expand the evidence citation and choose **Propose routing**. Switch to South operator to demonstrate tenant isolation, then switch to North reviewer to approve or reject. Approval displays the mock receipt, queue change, write count and projected ROI. Restart the demo to try the other outcome. The local server shares one SQLite-backed presenter session across tabs. Stop and relaunch with the same database to resume. Identity switching simulates authentication. Stop with Ctrl+C or select another port with `--port 8001`.

Run `python workflow_demo.py` with Python 3.10+ and type `approve` or `reject` after inspecting the cited guidance and proposed queue change. For unattended runs use `python workflow_demo.py --decision approve` or `--decision reject`. Each run starts fresh in memory. Run `python -B -m unittest test_workflow_demo` for the access, approval, stale-version and retry checks.

Case C-17 retrieves a passage by keyword after tenant and group filtering. A deterministic extractive answer cites the passage that supplies the proposed route. The delegated agent can propose actions; an independent simulated reviewer can authorize the mock queue update. Approval produces one receipt and prints a pilot projection from synthetic timing and cost inputs. Rejection leaves the case in intake. Edit [the fixture](demo_fixture.json) to change the corpus, case or economic assumptions.

The example uses fixed local identities, structured policy passages and an in-memory connector. Its ROI is illustrative, independent of script runtime. The [implementation guide](IMPLEMENTATION.md) describes identity verification, durable approvals, external connectors and live pilot measurement for a deployment.

### Original routing baseline

Requires Python 3.10+ and its standard library. From the repository root:

```sh
python replay.py
```

The starter models intake for an unnamed workflow. A case supplies evidence references and a conflict flag. The policy declares which evidence is required and which routes to recommend. The script prints the recommendation and its reason, compares it with the fixture label, and exits unsuccessfully on a mismatch. It simulates decision support only. A reviewer would own any subsequent action.

To adapt it, copy `example.json`, change the evidence names and routes, and replace the cases with examples from your decision table. Run `python replay.py your-workflow.json`. The starter supports three dispositions: missing evidence, conflicting evidence, and ready for review. Missing evidence takes precedence. Extend the decision function if your workflow requires another disposition.

## Fill in the project charter

- **Outcome:** When ___ happens, ___ needs to decide ___ so that ___.
- **Scope:** Include ___; send ___ to manual handling.
- **Evidence:** Source ___ is authoritative for ___; access is limited to ___.
- **Authority:** The system may propose ___; only ___ may approve ___.
- **Evaluation:** Compare ___ against ___ using ___ cases and the metric ___.
- **Release:** Expand when ___; pause when ___; ___ owns rollback.

For a portfolio walkthrough, show the original workflow, one decision end to end, a failure caught in replay, and the evidence behind the rollout decision. Label synthetic results explicitly.
