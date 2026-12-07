"""Run the real loopback approval workflow: python workflow_load.py --output results.json."""
import argparse
import http.client
import json
import math
import os
import platform
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from pathlib import Path
from urllib.parse import urlencode

from web_demo import WorkflowServer


@contextmanager
def server(root, phase="none"):
    process = subprocess.Popen([sys.executable, __file__, "--serve", str(root), phase],
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try:
        port = int(process.stdout.readline())
        yield process, port
    finally:
        if process.poll() is None:
            process.kill()
        process.wait(timeout=10)
        process.stdout.close()


def request(port, desk, action=None, token=None):
    headers = {"X-Demo-Desk": str(desk)}
    body = urlencode({"action": action, "token": token, "user": "North reviewer"}) if action else None
    with closing(http.client.HTTPConnection("127.0.0.1", port, timeout=30)) as conn:
        conn.request("POST" if action else "GET", "/", body, headers)
        response = conn.getresponse()
        data = response.read().decode()
        if response.status != (303 if action else 200):
            raise RuntimeError(f"Desk {desk}: HTTP {response.status}")
        if not action:
            return re.search(r'name="token" value="([^"]+)"', data)[1]
        return response.getheader("X-Demo-Receipt"), int(response.getheader("X-Commit-Size") or 0)


def prepare(port, desk):
    for action in ("propose", "switch"):
        request(port, desk, action, request(port, desk))
    return request(port, desk)


def check(root, expected):
    with closing(sqlite3.connect(root/"desk.sqlite")) as db:
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        rows = db.execute("SELECT desk, operation, receipt FROM workflow_receipts").fetchall()
        assert len(rows) == len(expected)
        assert {(i, op): value for i, op, value in rows} == expected
        for i, payload in db.execute("SELECT id,payload FROM session"):
            state = json.loads(payload)
            if i in {k[0] for k in expected}:
                assert state["case"]["queue"] == "specialist" and len(state["receipts"]) == 1
                assert state["outcome"] == expected[i, state["retry_token"]]


def mixed():
    # Six cycles of six spaced requests and one 32-request simultaneous release.
    arrivals = [(cycle*.4 + offset, label) for cycle in range(6)
                for offset, label in ([(j*.025,"sparse") for j in range(6)] + [(.20,"burst")]*32)]
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        with server(root) as (_, port), ThreadPoolExecutor(32) as pool:
            tokens = list(pool.map(lambda i: prepare(port,i), range(len(arrivals))))
            start = time.perf_counter()
            def run(i, due):
                receipt, size = request(port,i,"approve",tokens[i])
                end = time.perf_counter()-start
                assert receipt == "ACK-1 approved by reviewer" and 1 <= size <= 64
                return (i,tokens[i]), receipt, size, end, 1000*(end-due)
            futures = []
            for i,(due, _) in enumerate(arrivals):
                delay = start + due - time.perf_counter()
                if delay > 0:
                    time.sleep(delay)
                futures.append(pool.submit(run,i,due))
            records = [f.result() for f in futures]
            check(root,{key: receipt for key,receipt,*_ in records})
            p95 = {}
            for label in ("sparse","burst"):
                times = sorted(r[-1] for r,a in zip(records,arrivals) if a[1]==label)
                p95[label] = times[math.ceil(.95*len(times))-1]
            return dict(acks=len(records),acks_s=len(records)/max(r[3] for r in records),
                        scheduled_to_http_ack_p95_ms=p95,
                        acknowledgements_by_transaction_size=dict(Counter(r[2] for r in records)))


def crash(phase):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        with server(root,phase) as (process,port), ThreadPoolExecutor(16) as pool:
            tokens = list(pool.map(lambda i: prepare(port,i),range(40)))
            observed = {}
            for i in range(12):
                observed[i,tokens[i]] = request(port,i,"approve",tokens[i])[0]
            (root/"armed").touch()
            pending = [pool.submit(request,port,i,"approve",tokens[i]) for i in range(12,28)]
            timeout = time.monotonic()+15
            while not (root/"barrier").exists():
                if time.monotonic()>timeout:
                    raise RuntimeError("Crash checkpoint timed out")
                time.sleep(.002)
            process.kill()
            process.wait(timeout=10)
            for i,future in enumerate(pending,12):
                try:
                    observed[i,tokens[i]] = future.result()[0]
                except (OSError,http.client.HTTPException):
                    pass
        with closing(sqlite3.connect(root/"desk.sqlite")) as db:
            recovered = {(i,t):v for i,t,v in db.execute("SELECT * FROM workflow_receipts")}
        assert observed.items() <= recovered.items()
        if phase=="before_commit":
            assert len(recovered)==12
        else:
            assert len(recovered)>12
        with server(root) as (_,port):
            final = {(i,t):request(port,i,"approve",t)[0] for i,t in enumerate(tokens)}
            assert all(v=="ACK-1 approved by reviewer" for v in final.values())
            assert recovered.items() <= final.items()
            check(root,final)
        return dict(phase=phase, observed_before_kill=len(observed), recovered=len(recovered),
                    replayed=len(tokens), final_unique=len(final), lost_acks=0, duplicate_receipts=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", nargs=2, help=argparse.SUPPRESS)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.serve:
        root, fault = Path(args.serve[0]), args.serve[1]
        def checkpoint(phase):
            if phase == fault and (root/"armed").exists():
                (root/"barrier").touch()
                while True:
                    time.sleep(10)
        with WorkflowServer(("127.0.0.1",0),root/"desk.sqlite",checkpoint) as app:
            print(app.server_port,flush=True)
            # Prevent the subprocess stdout pipe filling with guidance during setup.
            sys.stdout = open(os.devnull,"w")
            app.serve_forever()
    else:
        result = dict(python=platform.python_version(),host=platform.platform(), sqlite=sqlite3.sqlite_version,
                      trials=[mixed() for _ in range(3)],
                      crash=[crash(phase) for phase in ("before_commit","after_commit","after_http_ack")])
        output=json.dumps(result,indent=2)
        if args.output:
            args.output.write_text(output+"\n",encoding="utf-8")
        print(output)
