"""Run from the repository root: python benchmark.py > benchmark-results.json"""
import contextlib
import io
import json
import math
import os
import platform
import sqlite3
import statistics
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter

from workflow_demo import MockQueue, OPERATOR, REVIEWER, propose

CASES = 4096
REPEATS = 3
FIXTURE = json.loads(Path(__file__).with_name("demo_fixture.json").read_text())


def trial(workers, persist):
    lock = threading.Lock()
    with tempfile.TemporaryDirectory() as folder:
        db = sqlite3.connect(Path(folder) / "ledger.db", check_same_thread=False)
        try:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("CREATE TABLE ledger (case_id TEXT PRIMARY KEY, receipt TEXT)")
            def run(index):
                start = perf_counter()
                case = dict(FIXTURE["case"], id=f"C-{index}")
                queue = MockQueue(case)
                docs = FIXTURE["documents"]
                proposal = propose(case, docs, OPERATOR)
                receipt = queue.apply_review(proposal, REVIEWER, docs, True)
                if queue.case["queue"] != "specialist" or len(queue.receipts) != 1:
                    raise RuntimeError("Unexpected routing outcome")
                routed = perf_counter()
                acquired = routed
                if persist:
                    with lock:
                        acquired = perf_counter()
                        with db:
                            db.execute("INSERT INTO ledger VALUES (?, ?)", (case["id"], receipt))
                finished = perf_counter()
                return finished-start, acquired-routed, finished-acquired

            with ThreadPoolExecutor(max_workers=workers) as pool:
                start = perf_counter()
                samples = list(pool.map(run, range(CASES)))
                elapsed = perf_counter()-start
            rows = db.execute("SELECT count(*) FROM ledger").fetchone()[0]
            if rows != (CASES if persist else 0):
                raise RuntimeError("Ledger verification failed")
        finally:
            db.close()
    service, wait, write = zip(*samples)
    return dict(workers=workers, persist=persist, verified_cases=CASES, ledger_rows=rows,
                elapsed_s=round(elapsed,4), cases_s=round(CASES/elapsed,1),
                worker_p95_ms=round(1000*sorted(service)[math.ceil(.95*CASES)-1],3),
                mean_writer_wait_ms=round(1000*statistics.mean(wait),3),
                mean_commit_ms=round(1000*statistics.mean(write),3))


if __name__ == "__main__":
    records = []
    # Alternate sweep direction to reduce warm-up/order bias.
    for repeat in range(REPEATS):
        settings = [(1, True), (8, True), (32, True), (128, True), (32, False)]
        for workers, persist in (settings if repeat % 2 == 0 else reversed(settings)):
            with contextlib.redirect_stdout(io.StringIO()):
                record = trial(workers, persist)
            records.append(dict(repeat=repeat+1, **record))
    print(json.dumps(dict(python=platform.python_version(), os=platform.platform(),
                          cpu=platform.processor(), logical_cpus=os.cpu_count(),
                          sqlite=sqlite3.sqlite_version, cases_per_trial=CASES, trials=records), indent=2))
