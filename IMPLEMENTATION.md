# Implement one enterprise workflow end to end

Start with one operator, one recurring decision, one authoritative source, and one reversible action. Use synthetic identifiers throughout your public portfolio. The running example is deliberately small: a reviewer requests guidance on case C-17 and can approve routing it to a specialist. Substitute your own evidence and action at each step.

Run `python replay.py` for the existing offline routing baseline. The stages below are implementation instructions for the system you build around it. Each stage ends with a demonstration and a reusable record.

## 0. Define the pilot boundary

1. Observe one routine case and one exception. Write down who triggers the work, which evidence changes the decision, who can act, and when the workflow is complete.
2. Fill in the [charter in the README](README.md#fill-in-the-project-charter). Choose a manual fallback, a deployment owner, and explicit stop conditions.
3. Create two synthetic tenants, two users with different access, one shared document, one restricted document, and one superseded version. Assign stable IDs and label expected answers before implementation. Reserve separate cases for final evaluation.
4. Copy the five linked templates to a project folder. Fill one row per distinct source, action, connector, or pilot cohort as appropriate. Record the policy version and owner with the decision.

## 1. Retrieve evidence under the caller's permissions

1. Complete the [retrieval contract](templates/retrieval.md) with the source owner. Identify authoritative tenant, row, document, field and group rules. Choose storage and model hosting that satisfy the customer's data boundary.
2. Ingest only approved fields. Carry source ID, version, tenant, classification, access scope, and citation location onto every chunk. Quarantine records with incomplete labels. Track updates, deletions and permission revocations independently of content changes.
3. Derive identity and tenant from the authenticated session. Restrict the search space using current source entitlements before ranking. Recheck returned IDs against authoritative access before putting text into a prompt. Fail closed if entitlement state is unavailable or too old.
4. Generate answers from permitted passages. Treat retrieved text as data. Cite versioned sources, reauthorize citation opens, and abstain when permitted evidence is insufficient. Keep caches scoped to identity, entitlement version and corpus version. Filter or disable sensitive prompt and trace retention.
5. **Demonstrate** the same query from both tenants, revoke access during a session, and reopen an old citation. Check answer text, snippets, counts, citations, caches and traces for restricted content. Measure correct citations and abstentions on the held-out set.

## 2. Give the agent bounded authority

1. Inventory operations in the [permission matrix](templates/permissions.md). Split reads, proposals, approvals and execution. Default unlisted actions to deny.
2. At a trusted gateway, verify the caller and workload identity. Resolve tenant and delegated scope server-side. Where supported, exchange for a short-lived credential bound to the downstream audience. Effective permission is the intersection of user grants, agent policy and connector scope.
3. Authorize each tool call against action, target, tenant and current case state. Validate structured arguments and allowlisted destinations. Keep credentials outside prompts and logs. For background work, define an explicit service principal and scope with an owner and expiry.
4. Record decision ID, actor, workload, resource, policy version and allow/deny outcome. Keep raw evidence and credentials out of the audit event.
5. **Demonstrate** a permitted read, denied cross-tenant read, expired delegation, and a read-only actor attempting to route a case. Verify denied actions never reach the connector.

## 3. Turn proposals into accountable human decisions

1. Use the [approval record](templates/approval.md) to specify what a reviewer signs. Persist an immutable proposal with canonical action arguments, target, tenant, evidence versions, proposer, expiry, and a unique ID.
2. Show the reviewer the proposed change, destination, evidence, and expected consequence. Provide approve, reject, and return-for-edit controls. Authenticate the reviewer and enforce any separation-of-duties rule.
3. Bind approval to the exact proposal revision. Edits create a new revision. Check expiry, source versions, reviewer authority and current execution permission before acting. Route changed evidence back to review.
4. Atomically claim the approved revision and persist the outbound operation key before dispatch. Record the downstream result. A timeout after dispatch creates an unknown outcome pending reconciliation.
5. **Demonstrate** rejection, changed evidence, expired approval and two simultaneous approve clicks. Show a single logical action and the chain from reviewer decision to connector receipt.

## 4. Integrate one system of record

1. Complete the [connector contract](templates/integration.md). Map stable IDs, schema, ownership, consistency expectations and error semantics. Implement a synthetic adapter first, then a read-only sandbox adapter.
2. Normalize source records into the same evidence contract as the fixtures. Validate types, units, pagination and version fields. Commit sync checkpoints only after records persist. Handle duplicate pages, deletions and late updates.
3. Expose one narrowly typed write such as route_case(case_id, queue_id, expected_version). Use the approved operation key across retries and a conditional update where supported. Apply the same checks whether the transport is an API, batch job or MCP tool.
4. Simulate an acknowledgement lost after a successful write. Look up the operation by key or reconcile against authoritative history. If the source cannot confirm the outcome or deduplicate a retry, stop and assign a human reconciliation task.
5. **Demonstrate** a successful sandbox read, schema rejection, concurrent target change and lost acknowledgement. Disable new writes, drain or reconcile in-flight operations, and show how the operator resumes manual work.

## 5. Prove the outcome and decide whether to expand

1. Fill the [ROI worksheet](templates/roi.md) before rollout. Define the eligible population, unit of work, quality guardrails, economic owner and decision date. Capture current handling and rework time.
2. Replay held-out cases, then run in shadow mode with writes disabled. Measure errors by severity, evidence coverage, abstentions, latency and cost per eligible case. Investigate failures before live exposure.
3. Pilot with a bounded cohort. Compare similar case mixes across assisted and baseline arms. Count review, failures, fallbacks and rework in the assisted arm. Record sample size and observation window. Use mean touch time for aggregate labor estimates and median for typical experience.
4. Calculate capacity value, incremental operating cost and separately verified cash impact using the worksheet. Include implementation cost in the investment decision. Stress-test lower adoption and lower time savings.
5. **Demonstrate** a go, hold or rollback decision against the pre-agreed thresholds. Assign an owner for error review and permission changes. Have an operator investigate a trace, disable writes and run the manual fallback before handover.
