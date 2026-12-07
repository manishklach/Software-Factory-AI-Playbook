# Approval record and state transitions

| Immutable proposal fields | Fill for this workflow |
| --- | --- |
| Proposal ID / revision / tenant / case ID | ___ |
| Action / canonical arguments / destination | ___ |
| Evidence IDs and versions / target version | ___ |
| Proposer / creation / expiry | ___ |
| Authorized reviewer role / independence rule | ___ |
| Reviewer ID / decision / timestamp / reason | ___ |
| Operation key / connector receipt / reconciliation owner | ___ |

| From | Event and guard | To |
| --- | --- | --- |
| Proposed | Eligible reviewer approves current revision before expiry | Approved |
| Proposed | Reject or request edits | Rejected or superseded |
| Approved | Expired or evidence changed | Expired or superseded |
| Approved | Execution authorized, revision atomically claimed | Executing |
| Executing | Confirmed receipt | Completed |
| Executing | Ambiguous outcome | Awaiting reconciliation |
| Awaiting reconciliation | Authoritative history confirms success | Completed |

Define terminal failure handling, retry authority, evidence retention and escalation time: ___. Capture observed states for duplicate approval, stale evidence, and timeout after dispatch: ___.
