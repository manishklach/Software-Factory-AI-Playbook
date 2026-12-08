# Worked engagement · Routing service exceptions

All organizations, observations, targets and measurements below are illustrative. This case shows how to structure a customer decision. The repository's measured SQLite and HTTP benchmarks cover technical throughput and recovery.

## Sponsor question and discovery notes

A service director asks for an assistant to route exceptions to the right specialist. The analyst opens an intake case, searches policy, chooses a destination and transfers the case. The receiving team sometimes returns it, which creates a second round of work. Finance wants to know whether quicker routing changes actual spend. The service owner also cares about getting an urgent case to the right team on its first transfer.

| Observed case in this example | What the analyst does | Design consequence |
| --- | --- | --- |
| Routine C-17 | Finds a policy passage and copies the destination into the service desk | Show the passage and proposed destination directly in the existing queue |
| Missing classification | Calls the submitting team and waits for a correction | Ask for the missing field and preserve the case owner |
| Two policies disagree | Checks effective dates with the regional lead | Use the authoritative revision and escalate unresolved conflicts |
| Transfer acknowledgement disappears | Checks target history before deciding whether to resend | Qualify the connector and assign a reconciliation owner |

**Pilot charter.** One team, one tenant, ordinary specialist routing only. Exclude urgent and cross-region cases. The model may draft a proposal. An independent reviewer owns the decision. The target accepts a versioned route change. The sponsor owns rollout, the queue manager owns manual fallback, and the integration owner investigates unknown writes.

## Baseline and pilot design

Assume 600 eligible cases per month. Sample 100 baseline and 100 assisted cases with comparable complexity and observation windows. Include time spent reading citations, correcting proposals and handling returns. Independently adjudicate all 200 cases within the same follow-up window. Pre-agree to hold expansion on any unauthorized action, lower final routing correctness, or less than two minutes saved per correctly completed case.

| Illustrative observation | Baseline | Assisted |
| --- | ---: | ---: |
| Eligible cases sampled | 100 | 100 |
| Correct completions by end of window | 96 | 97 |
| Total analyst minutes including review, rework and unresolved cases | 1,200 | 800 |
| Minutes per correctly completed case | 12.50 | 8.25 |
| Mean touch minutes per eligible case | 12 | 8 |
| Unauthorized writes observed | 0 | 0 |

A difference of one correct case in a sample this small offers little precision about a change in quality. Inspect the three assisted failures individually. In this example, two lacked a region field and one referenced a superseded policy. Fix the intake validation and replay the stale-policy case before onboarding another team.

## Economics and decision memo

At 50% assisted adoption, 600 × 0.5 × (12 − 8) / 60 releases **20 hours per month**. At 40 currency units/hour, the capacity value is **800/month**. If finance independently verifies 300/month of avoided overtime, an implementation costing 1,200 plus 100/month to operate yields a first-year cash ROI of **50%**: (3,600 − 2,400) / 2,400. Counting capacity value again would double-count labor. Without evidence of avoided spend, report capacity and cost, and leave realized cash ROI unsubstantiated.

**Illustrative decision: continue the bounded pilot.** The time target cleared and observed correctness held. Before expanding, the queue manager will remeasure two weeks of cases with missing region data, the integration owner will run lost-ack tests against the second team's sandbox, and finance will compare overtime records against the agreed baseline. Pause writes on an unauthorized action. Leave proposal drafting and manual routing available while investigating.

**Customer handover.** Give the queue manager a case trace and ask them to explain the evidence, reviewer, target receipt and remaining work. Give a second application team the contract runner and a blank adapter specification. Their ability to reproduce the results establishes whether the implementation transfers. [Workflow demo](https://manishklach.github.io/Software-Factory-AI-Playbook/) · [Operations runbook](operations.md)
