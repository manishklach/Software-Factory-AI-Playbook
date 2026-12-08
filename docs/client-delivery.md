# Delivering an AI workflow to a customer

A sponsor asks, “Can AI handle our exceptions?” Start with the person who closes an exception. Ask them to open yesterday’s case, show the screen where they made the decision, and locate the record that proves what happened. This reveals the unit of work, the relevant evidence, and the part of the job somebody still owns when a connector fails.

## Three engagements and their decisions

| Engagement | Customer participants | Consultant’s work | Decision and deliverable |
| --- | --- | --- | --- |
| Workflow assessment | Sponsor, operator, process owner, source-system owner | Observe cases, reconstruct baseline, identify alternatives and price the unknowns | Sponsor chooses a bounded pilot, an upstream process fix, or deferral. Deliver the signed charter and baseline. |
| Bounded pilot | Workflow owner, reviewers, integration engineer, finance partner | Build one vertical slice, replay held-out cases, run shadow and assisted cohorts | Owner chooses expansion, revision or shutdown. Deliver deployment evidence, an economics worksheet and decision memo. |
| Rollout and improvement | Application owners, platform team, operations and support | Transfer ownership, qualify the next adapter, rehearse recovery, evaluate changes | Each application owner accepts a release, support responsibility, and rollback criteria. |

Define access, customer staffing and sample availability before estimating work. In a statement of work, specify the eligible case family, source and target systems, read/write permissions, number of pilot teams, acceptance evidence and who signs. Price discovery separately when data quality or target recovery behavior is unknown. Treat a second business unit, language, write action or residency boundary as an explicit scope decision.

## 1. Run the assessment

1. **Observe the distribution of work.** Sample ordinary cases, expensive exceptions, abandoned work and reopened cases. Capture the trigger, queue, fields read, decisions, systems touched, waiting time and failure owner. A set of successful closed tickets alone biases the baseline.
2. **Follow the evidence upstream.** Ask where the operator checks a disputed value, who maintains it, and which version existed when the original decision was made. Inspect two records that disagree. Record the precedence rule or route the conflict to its owner.
3. **Separate the delays.** Mark touch time, time waiting on information and time waiting for approval. If a two-day wait comes from a missing receiving record, the first change might be a source-system notification. Faster summaries alone would leave the queue stuck.
4. **Choose an intervention.** Use deterministic automation for joins, arithmetic, deadlines and explicit routing rules. Use retrieval where a decision depends on finding current policy. Add model judgment where unstructured language must be interpreted, and give it an abstention path. Keep a manual queue for rare, high-consequence cases.
5. **Select one pilot.** Compare frequency, improvement potential, evidence availability, reversal cost, connector readiness and the owner’s capacity to review. Record why the runner-up was deferred. Specify what new evidence would change the choice.
6. **Measure the starting point.** Sample the eligible population over a stated interval. Define what counts as correct completion, who adjudicates disagreements and when reopened cases count as rework. Agree on the decision date before model selection.

## 2. Design the workflow around the decision

```mermaid
flowchart TD
  E["Business event in system of record"] --> I["Intake: identity, eligibility, duplicate check"]
  I --> R["Retrieve current evidence under delegated access"]
  R --> D{"Enough evidence for a decision?"}
  D -->|No| M["Manual queue with missing or conflicting fields"]
  D -->|Yes| P["Rules and model produce a cited proposal"]
  P --> V["Validate schema, source revisions and allowed destination"]
  V --> H["Independent reviewer sees proposed change"]
  H -->|Approve| W["Recheck permissions and expiry; record write intent"]
  W --> T["Target connector"]
  T -->|Receipt| C["Complete and record outcome"]
  T -->|Ambiguous result| Q["Reconcile or assign owner"]
  C --> F["Measure correctness, rework, time and cost"]
  M --> F
  Q --> F
  F --> G["Evaluate one change on held-out cases"]
```

Walk the client through a failure before the happy path. In the lost-acknowledgement demo, the target may have acted even when the caller received no response. Ask the system owner which authoritative record could settle that question and which operator owns the investigation. Capture that answer in the connector contract before enabling writes. [Interactive example](https://manishklach.github.io/Software-Factory-AI-Playbook/conformance.html) · [Connector contract](../templates/integration.md)

## 3. Implement a vertical slice

| Step | Implementation detail | Acceptance evidence |
| --- | --- | --- |
| Intake | Normalize events into case ID, tenant, actor, source version and requested outcome. Deduplicate redeliveries. | Replay a duplicate event and show one open case. |
| Knowledge | Join documents to source IDs, page or row locations, validity dates and grants. Propagate deletion and revocation. | Authorized and restricted users ask the same question. Only permitted sources reach inference. [Retrieval contract](../templates/retrieval.md) |
| Interpretation | Define a structured result with action, arguments, supporting evidence and missing fields. Version the prompt, model and policy together. | A held-out case with insufficient evidence abstains. A plausible but fabricated citation fails validation. |
| Authority | Issue a bounded identity per worker. Keep proposal, approval and execution capabilities distinct. Scope credentials by tenant, tool, action and resource. | A drafting worker cannot execute a write. Reviewers lose access on revocation. [Permission matrix](../templates/permissions.md) |
| Approval | Present the actual change, source, consequence and deadline in the existing work queue. Edits create a new revision. | Change a source while the reviewer is reading. The stale proposal produces zero writes. [Approval record](../templates/approval.md) |
| Target write | Persist intent and stable operation key. Verify the expected target version. Retain the receipt or assign reconciliation. | Lose the reply after commit and demonstrate the target-specific recovery behavior. [Adapter conformance](conformance.md) |
| Operations | Expose queue age, fallback volume, denied writes, reconciliation backlog, inference cost and reviewer time. Assign a person to each actionable alert. | Customer staff trace one case, suspend writes and finish pending work manually. |

Decide hosting with the data owner. A managed model, private endpoint or local model can serve the same decision contract. Record what leaves the trust boundary, retention and deletion behavior, expected latency, offline update mechanism and unit cost. Requalify the workflow when any of these assumptions changes.

## 4. Move from replay to evidence of value

- **Historical replay.** Reconstruct what was knowable at decision time. Hold back later resolution notes. Label acceptable outcomes, missing evidence and severity. Score incorrect writes separately from unnecessary abstentions.
- **Shadow operation.** Generate proposals beside live work with writes disabled. Compare decisions, record discrepancies and inspect how often sources change before review. Shadow mode can establish quality and latency. It cannot directly measure time saved by an operator who never saw the proposal.
- **Assisted pilot.** Start with one queue and a named reviewer. Alternate or randomize comparable work where practical. Include rejected drafts, escalation, rework, reconciliations and setup time in the measurement boundary. Observe whether reviewers actually open the citation.
- **Decision review.** Show denominators and case mix. Report mean time for capacity planning, tail time for service levels, and verified costs separately. A quality regression can outweigh a favorable mean. Record the decision, dissent and next observation window. [ROI worksheet](../templates/roi.md)

## 5. Transfer ownership and expand

| Design choice | SME pilot | Large enterprise adoption |
| --- | --- | --- |
| Operating footprint | One queue, one source, one reversible write and one operator who knows the fallback | Same initial scope, plus a second team that independently qualifies its adapter |
| Platform responsibility | One application owner manages secrets, releases, backups and incident response | Central team owns policy versions, contract tests, regional deployment patterns and reporting |
| Business responsibility | Process owner approves eligible cases and staffing | Each business unit owns local grants, review thresholds, authoritative records and customer outcomes |
| Rollout gate | Owner resolves a failed case and restores a prior version | Report applications in scope, versions deployed, conformance results, open exceptions and their owners |
| Capacity planning | Measure arrival bursts, review minutes and target rate limits | Load-test isolated cells, noisy tenants, residency failover, model quotas and downstream bottlenecks |

Run a handover drill with the consultant observing silently. Have the customer investigate a bad proposal, disable writes, identify in-flight actions and reopen the manual queue. Ask operations to show which request remains ambiguous and who is handling it. Give finance the baseline, normalization method and attribution assumptions.

After rollout, review exception samples and reviewer overrides with the operator. Turn recurring deterministic corrections into code or contract tests. Evaluate changes to retrieval, prompts or models on held-out cases, then canary them under the same business and risk thresholds. A policy owner should be able to explain why the new version earned wider rollout.

**Start an engagement:** [Worked pilot and decision memo](client-case.md) · [Agent roles and deployment boundaries](agent-catalog.md) · [Copyable engagement brief](../templates/engagement.md)
