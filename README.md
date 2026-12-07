# Forward Deployed Engineering Workflow Playbook

A reusable build plan for turning an enterprise workflow into a measured AI pilot. Choose the industry, operator, and business outcome during discovery. Start with one decision that recurs often enough to evaluate. Keep the evidence contract, replay method, approval boundary, and handover procedure reusable across projects.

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

**Browser walkthrough.** Run `python web_demo.py` and open [the local review desk](http://127.0.0.1:8000/). As North operator, expand the evidence citation and choose **Propose routing**. Switch to South operator to demonstrate tenant isolation, then switch to North reviewer to approve or reject. Approval displays the mock receipt, queue change, write count and projected ROI. Restart the demo to try the other outcome. The local server shares one in-memory presenter session across tabs. Identity switching simulates authentication. Stop with Ctrl+C or select another port with `--port 8001`.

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
