"""python batch_benchmark.py --output results.json (stdlib only)."""
import argparse
import contextlib
import io
import itertools
import json
import math
import os
import platform
import sqlite3
import statistics
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter

from benchmark import CASES, FIXTURE, REPEATS, trial
from workflow_demo import OPERATOR, REVIEWER, MockQueue, propose

WORKERS = 32


def prepare(i):
    case = dict(FIXTURE["case"], id=f"C-{i}")
    queue = MockQueue(case)
    with_docs = FIXTURE["documents"]
    proposal = propose(case, with_docs, OPERATOR)
    receipt = queue.apply_review(proposal, REVIEWER, with_docs, True)
    if queue.case["queue"] != "specialist" or len(queue.receipts) != 1:
        raise RuntimeError("Routing check failed")
    return case["id"], case["id"] + "/" + receipt


def connect(path):
    db = sqlite3.connect(path)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=FULL")
    db.execute("CREATE TABLE IF NOT EXISTS ledger (id TEXT PRIMARY KEY, receipt TEXT NOT NULL)")
    return db


def write_batch(db, rows, checkpoint):
    # Preserve the original value on replay and reject conflicting reuse of a key.
    with db:
        db.executemany("INSERT INTO ledger VALUES (?, ?) ON CONFLICT(id) DO NOTHING", rows)
        keys = [key for key, _ in rows]
        stored = dict(db.execute("SELECT id,receipt FROM ledger WHERE id IN (" +
                                 ",".join("?" for _ in keys) + ")", keys))
        if stored != dict(rows):
            raise RuntimeError("Receipt conflict")
        checkpoint("before_commit")
    checkpoint("after_commit")
    return [(key, stored[key]) for key in keys]


def throughput(size):
    with tempfile.TemporaryDirectory() as folder, contextlib.closing(connect(Path(folder)/"ledger")) as db:
        commits = []
        start = perf_counter()
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            stream = pool.map(prepare, range(CASES))
            while rows := list(itertools.islice(stream, size)):
                tick = perf_counter()
                write_batch(db, rows, lambda phase: None)
                commits.append(1000*(perf_counter()-tick))
        elapsed = perf_counter()-start
        if db.execute("SELECT COUNT(*) FROM ledger").fetchone()[0] != CASES:
            raise RuntimeError("Incomplete ledger")
    return dict(batch_size=size, verified_cases=CASES, elapsed_s=elapsed,
                cases_s=CASES/elapsed, transactions=len(commits),
                transaction_p95_ms=sorted(commits)[math.ceil(.95*len(commits))-1])


def child(path, fault):
    # Use a pipe for externally observed ACKs. A parked child holds the exact crash window.
    out = sys.stdout
    with contextlib.closing(connect(path)) as db, contextlib.redirect_stdout(io.StringIO()):
        for base in range(0, 256, 16):
            def checkpoint(phase):
                if base == 128 and phase == fault:
                    print("KILL", file=out, flush=True)
                    sys.stdin.readline()
                    raise RuntimeError("Crash barrier unexpectedly released")
            rows = [prepare(i) for i in range(base, base+16)]
            for j, receipt in enumerate(write_batch(db, rows, checkpoint)):
                print(json.dumps(receipt), file=out, flush=True)
                if j == 7:
                    checkpoint("partial_ack")


def recover(fault):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)/"ledger"
        cmd = [sys.executable, __file__, "--child", str(path)]
        seen = {}
        with subprocess.Popen(cmd+[fault], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as p:
            for line in p.stdout:
                if line.strip() == "KILL":
                    p.kill()
                    break
                key, value = json.loads(line)
                if key in seen:
                    raise RuntimeError("Duplicate first-pass ACK")
                seen[key] = value
            if p.wait(timeout=30) == 0:
                raise RuntimeError("Writer was not killed")
        with contextlib.closing(connect(path)) as db:
            recovered = dict(db.execute("SELECT * FROM ledger"))
            if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                raise RuntimeError("Integrity check failed")
        expected_rows = 128 if fault == "before_commit" else 144
        expected_acks = 136 if fault == "partial_ack" else 128
        if len(seen) != expected_acks or len(recovered) != expected_rows or not seen.items() <= recovered.items():
            raise RuntimeError("Unexpected recovered state")
        replay = [json.loads(line) for line in subprocess.check_output(cmd+["none"], text=True).splitlines()]
        with contextlib.closing(connect(path)) as db:
            final = dict(db.execute("SELECT * FROM ledger"))
        if len(replay) != 256 or len(final) != 256 or dict(replay) != final or not recovered.items() <= final.items():
            raise RuntimeError("Replay lost or changed receipts")
        return dict(kill_point=fault, observed_acks=len(seen), recovered_before_retry=len(recovered),
                    final_rows=len(final), acknowledged_lost=0, duplicate_logical_receipts=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--child", nargs=2, help=argparse.SUPPRESS)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.child:
        child(*args.child)
        sys.exit()
    trials = []
    for repeat in range(REPEATS):
        sizes = [0, 1, 16, 64]
        for size in sizes[repeat:]+sizes[:repeat]:
            with contextlib.redirect_stdout(io.StringIO()):
                result = throughput(size) if size else trial(WORKERS, True)
            trials.append(dict(writer="queued" if size else "original", repeat=repeat+1, **result))
    data = dict(python=sys.version.split()[0], platform=platform.platform(), cpu=platform.processor(),
                logical_cpus=os.cpu_count(), sqlite=sqlite3.sqlite_version, workers=WORKERS, trials=trials,
                crashes=[recover(f) for f in ("before_commit","after_commit","partial_ack")])
    report = json.dumps(data, indent=2)
    if args.output:
        args.output.write_text(report+"\n", encoding="utf-8")
    else:
        print(report)
