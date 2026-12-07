"""Replay open-loop receipt arrivals: python arrival_benchmark.py --output results.json."""
import argparse
import json
import math
import os
import platform
import random
import sqlite3
import statistics
import tempfile
import time
from contextlib import closing
from pathlib import Path

from batch_benchmark import connect, write_batch


def schedule(profile):
    if profile == "sparse":
        return [i * .025 for i in range(80)]
    # Simultaneous arrivals and a partial final group in every burst.
    return [burst * .125 for burst in range(16) for _ in range(97)]


def trial(profile, capacity, flush_ms):
    arrivals = schedule(profile)
    rows = [(f"C-{i}", f"ACK-{i}") for i in range(len(arrivals))]
    latencies = []
    commits = 0
    with tempfile.TemporaryDirectory() as folder, closing(connect(Path(folder)/"ledger")) as db:
        start = time.perf_counter()
        first = 0
        while first < len(rows):
            # All inputs have known release times. A full batch may flush immediately;
            # a partial batch waits until the oldest receipt's deadline, even at EOF.
            full = first + capacity - 1
            deadline = arrivals[first] + flush_ms / 1000
            target = min(deadline, arrivals[full]) if full < len(rows) else deadline
            while (remaining := start + target - time.perf_counter()) > 0:
                time.sleep(remaining)
            ready = time.perf_counter() - start
            end = first + 1
            while end < min(first + capacity, len(rows)) and arrivals[end] <= ready:
                end += 1
            batch = rows[first:end]
            receipts = write_batch(db, batch, lambda phase: None)
            ack = time.perf_counter() - start
            if receipts != batch:
                raise ValueError("Unexpected acknowledgement")
            latencies.extend(1000*(ack-due) for due in arrivals[first:end])
            commits += 1
            first = end
        if dict(db.execute("SELECT * FROM ledger")) != dict(rows):
            raise ValueError("Ledger differs from submitted receipts")
    return dict(profile=profile, capacity=capacity, flush_ms=flush_ms, receipts=len(rows),
                elapsed_s=ack, throughput=len(rows)/ack, commits=commits,
                p95_ms=sorted(latencies)[math.ceil(.95*len(rows))-1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    records = []
    for repeat in range(3):
        settings = [(profile, size, ms) for profile in ("sparse", "bursty")
                    for size, ms in [(1, 0), (16, 1), (16, 5), (16, 20),
                                     (64, 1), (64, 5), (64, 20)]]
        random.Random(42 + repeat).shuffle(settings)
        for setting in settings:
            records.append(dict(repeat=repeat+1, **trial(*setting)))
    output = json.dumps(dict(python=platform.python_version(), platform=platform.platform(),
                             cpu=platform.processor(), logical_cpus=os.cpu_count(),
                             sqlite=sqlite3.sqlite_version, trials=records), indent=2)
    if args.output:
        args.output.write_text(output+"\n", encoding="utf-8")
    else:
        print(output)
