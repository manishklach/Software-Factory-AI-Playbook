"""Offline synthetic enterprise workflow. Run with --help for review modes."""
import argparse
import json
import time
from dataclasses import dataclass
from pathlib import Path
from statistics import mean


@dataclass(frozen=True)
class Identity:
    name: str
    tenant: str
    groups: frozenset
    grants: frozenset
    subject: str


@dataclass(frozen=True)
class Proposal:
    case_id: str
    case_version: int
    source: str
    source_version: int
    destination: str
    proposer: str
    expires_at: float = 0


OPERATOR = Identity("operator", "north", frozenset({"casework"}), frozenset({"read", "propose"}), "north/op-1")
REVIEWER = Identity("reviewer", "north", frozenset({"casework"}), frozenset({"read", "approve"}), "north/rev-1")
AGENT_SCOPE = frozenset({"read", "propose"})


def retrieve(docs, case, actor):
    if actor.tenant != case["tenant"] or "read" not in (actor.grants & AGENT_SCOPE):
        raise PermissionError("Case access denied")
    terms = set(case["query"].lower().split())
    eligible = [d for d in docs if d["tenant"] == actor.tenant and d["group"] in actor.groups]
    ranked = [(len(terms & set(d["text"].lower().split())), d) for d in eligible]
    score, doc = max(ranked, key=lambda item: item[0], default=(0, None))
    return doc if terms and score == len(terms) else None


def propose(case, docs, actor):
    if "propose" not in (actor.grants & AGENT_SCOPE):
        raise PermissionError("Proposal denied")
    doc = retrieve(docs, case, actor)
    if doc is None:
        return None
    print(f'Guidance: {doc["text"]} [{doc["id"]} v{doc["version"]}]')
    return Proposal(case["id"], case["version"], doc["id"], doc["version"], doc["route"], actor.subject, time.time() + 900)


class MockQueue:
    def __init__(self, case):
        self.case = case.copy()
        self.receipts = {}

    def apply_review(self, proposal, reviewer, docs, approved):
        if "approve" not in reviewer.grants or reviewer.subject == proposal.proposer:
            raise PermissionError("Independent reviewer required")
        doc = retrieve(docs, self.case, reviewer)
        if not approved:
            return "Rejected; no write"
        if proposal in self.receipts:
            return self.receipts[proposal]
        if time.time() >= proposal.expires_at:
            raise ValueError("Approval window expired")
        if not doc or (doc["id"], doc["version"], doc["route"]) != (
            proposal.source, proposal.source_version, proposal.destination
        ):
            raise ValueError("Evidence changed or access revoked")
        if (self.case["id"], self.case["version"]) != (proposal.case_id, proposal.case_version):
            raise ValueError("Case changed; request fresh approval")
        self.case.update(queue=proposal.destination, version=proposal.case_version + 1)
        receipt = f"ACK-{len(self.receipts) + 1} approved by {reviewer.name}"
        self.receipts[proposal] = receipt
        return receipt


def projection(pilot):
    minutes = mean(pilot["baseline_minutes"]) - mean(pilot["assisted_minutes"])
    hours = pilot["monthly_eligible"] * pilot["assisted_share"] * minutes / 60
    cost = pilot["setup_cost"] + 12 * pilot["monthly_cost"]
    benefit = 12 * pilot["assumed_monthly_avoided_spend"]
    return hours, cost, benefit


def report(pilot):
    hours, cost, benefit = projection(pilot)
    print(f'Synthetic projection: {hours:g} capacity hours/month, valued at {hours * pilot["hourly_rate"]:g}.')
    print(f'12-month cash ROI using assumed avoided spend: {(benefit - cost) / cost:.0%}.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--decision", choices=["approve", "reject"],
                        help="Script the simulated reviewer. Default prompts for a human decision.")
    args = parser.parse_args()
    data = json.loads(Path(__file__).with_name("demo_fixture.json").read_text(encoding="utf-8"))
    queue = MockQueue(data["case"])
    proposal = propose(queue.case, data["documents"], OPERATOR)
    if proposal is None:
        print("Insufficient authorized evidence; manual review")
        return
    print(f"Proposal by {proposal.proposer}: route {proposal.case_id} v{proposal.case_version} to {proposal.destination}.")
    try:
        queue.apply_review(proposal, OPERATOR, data["documents"], True)
    except PermissionError as error:
        print(f"Agent self-approval denied: {error}")
    decision = args.decision or input("As the synthetic reviewer, type approve to commit, or reject: ").strip()
    receipt = queue.apply_review(proposal, REVIEWER, data["documents"], decision == "approve")
    print(f'{receipt} | current queue: {queue.case["queue"]} | writes: {len(queue.receipts)}')
    if queue.receipts:
        report(data["pilot"])
    else:
        print("No completed action for this run; projection skipped.")


if __name__ == "__main__":
    main()
