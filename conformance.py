"""Run the portable approval and receipt vectors. See docs/conformance.md."""
import argparse
import json
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from pathlib import Path

from receipt_writer import ReceiptWriter

ROOT = Path(__file__).resolve().parent


class SQLiteTarget:
    def __init__(self, path):
        self.path = path
        self.writer = ReceiptWriter(path)

    def apply(self, key, action):
        value = "ACK/" + key
        self.writer.save(1, json.dumps(action), (key, value))
        return value

    def lookup(self, key):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT receipt FROM workflow_receipts WHERE desk=1 AND operation=?", (key,)).fetchone()
        return row[0] if row else None

    def close(self):
        self.writer.close()


class OpaqueTarget:
    """Legacy target fixture. Its caller has no deduplication or lookup API."""
    def __init__(self):
        self.effects = []

    def apply(self, key, action):
        self.effects.append(action.copy())
        return f"LEGACY-{len(self.effects)}"

    def close(self):
        pass


class Transport:
    def __init__(self, target, drop_ack):
        self.target = target
        self.drop_ack = drop_ack
        self.calls = 0

    def send(self, key, action):
        self.calls += 1
        receipt = self.target.apply(key, action)
        if self.drop_ack:
            raise TimeoutError("Acknowledgement lost after target commit")
        return receipt


def dispatch(journal, transport, proposal, context, now, trace):
    key = "route/" + proposal["case_id"] + "/revision-" + str(proposal["revision"])
    if context.get("reviewer", "north/rev-1") == proposal["proposer"] or not context.get("grant", True):
        return "denied", None
    row = journal.execute("SELECT state,receipt FROM operations WHERE op=?", (key,)).fetchone()
    if row:
        return row
    if context.get("decision", "approved") != "approved" or now >= proposal["expires_at"] or any(context.get(field, proposal[field]) != proposal[field]
            for field in ("destination", "case_version", "source_version")):
        return "denied", None
    # Persist a conservative recovery state before crossing the target boundary.
    with journal:
        journal.execute("INSERT INTO operations VALUES (?, 'reconciliation', NULL)", (key,))
    trace.append("Dispatched the approved revision")
    try:
        receipt = transport.send(key, proposal)
    except TimeoutError:
        trace.append("Target committed; transport discarded the acknowledgement")
        target = transport.target
        receipt = target.lookup(key) if hasattr(target, "lookup") else None
        if receipt is None:
            trace.append("Outcome unknown. Assign to the integration owner; automatic dispatch stopped")
            return "reconciliation", None
        trace.append("Recovered receipt by operation key")
    with journal:
        journal.execute("UPDATE operations SET state='completed',receipt=? WHERE op=?", (receipt,key))
    return "completed", receipt


def adapter_run(request, profile):
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        target = SQLiteTarget(folder/"target.db") if profile == "lookup" else OpaqueTarget()
        transport = Transport(target, request["context"].get("drop_ack",False))
        path = folder/"journal.db"
        journal = sqlite3.connect(path)
        journal.execute("CREATE TABLE operations(op TEXT PRIMARY KEY,state TEXT,receipt TEXT)")
        trace, observations = [], []
        try:
            for step in request["steps"]:
                if step == "restart":
                    journal.close()
                    journal = sqlite3.connect(path)
                    state, receipt = journal.execute("SELECT state,receipt FROM operations").fetchone()
                    trace.append("Reopened the workflow journal")
                else:
                    state, receipt = dispatch(journal,transport,request["proposal"],request["context"],
                        request["clock"]+request["context"].get("elapsed",0),trace)
                observations.append(dict(step=step,state=state,receipt=receipt))
            if profile == "lookup":
                with closing(sqlite3.connect(target.path)) as db:
                    effects = db.execute("SELECT COUNT(*) FROM workflow_receipts").fetchone()[0]
            else:
                effects = len(target.effects)
            return dict(observations=observations, calls=transport.calls,
                        effects=effects, trace=trace)
        finally:
            target.close()
            journal.close()


def suite(profile, command=None):
    vectors = json.loads((ROOT/"conformance-v1.json").read_text())
    results = []
    for case in vectors["scenarios"]:
        request = {k:vectors[k] for k in ("version","clock","proposal")}
        request.update({k:case[k] for k in ("id","context","steps")})
        result = adapter_run(request, profile) if not command else json.loads(subprocess.run(
            command, input=json.dumps(request),capture_output=True,text=True,check=True,timeout=30).stdout)
        expected = case["expect"]
        states = expected["states"]
        if isinstance(states,dict):
            states = states[profile]
        obs = result["observations"]
        receipts = [o["receipt"] for o in obs if o["state"]=="completed"]
        passed = ([o["step"] for o in obs]==case["steps"] and [o["state"] for o in obs]==states
                  and result["calls"]==expected["calls"] and result["effects"]==expected["effects"]
                  and all(isinstance(r,str) and r for r in receipts) and len(set(receipts))<=1
                  and all(o["receipt"] is None for o in obs if o["state"]!="completed"))
        results.append(dict(id=case["id"],passed=passed,**result))
    return results


def walkthrough():
    report = {p:suite(p) for p in ("lookup","opaque")}
    if not all(row["passed"] for rows in report.values() for row in rows):
        raise RuntimeError("Adapter conformance failed")
    template = (ROOT/"docs/conformance.html").read_text(encoding="utf-8")
    return template.replace("REPORT_JSON",json.dumps(report).replace("<","\\u003c"))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile",choices=["lookup","opaque"])
    parser.add_argument("--driver", action="store_true", help="Serve one JSON request on stdin")
    parser.add_argument("--adapter",nargs=argparse.REMAINDER,help="External executable and arguments (last option)")
    args=parser.parse_args()
    if args.driver:
        if not args.profile or args.adapter:
            parser.error("Driver mode requires exactly one bundled profile")
        print(json.dumps(adapter_run(json.load(sys.stdin), args.profile)))
        sys.exit()
    if args.adapter and not args.profile:
        parser.error("Choose the adapter capability profile")
    report={p:suite(p,args.adapter) for p in ([args.profile] if args.profile else ["lookup","opaque"])}
    print(json.dumps(report,indent=2))
    sys.exit(int(any(not r["passed"] for cases in report.values() for r in cases)))
