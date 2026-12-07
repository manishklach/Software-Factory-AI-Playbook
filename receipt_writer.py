"""Single-process SQLite group commit for independent workflow desks."""
import queue
import sqlite3
import threading
import time
from concurrent.futures import Future
from contextlib import closing


class ReceiptWriter:
    def __init__(self, path, checkpoint=lambda phase: None):
        self.path = path
        self.checkpoint = checkpoint
        self.pending = queue.Queue()
        with closing(sqlite3.connect(path)) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("CREATE TABLE IF NOT EXISTS session (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)")
            db.execute("""CREATE TABLE IF NOT EXISTS workflow_receipts
                          (desk INTEGER, operation TEXT, receipt TEXT NOT NULL,
                           PRIMARY KEY(desk, operation))""")
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def save(self, desk, payload, receipt):
        done = Future()
        self.pending.put((time.monotonic(), desk, payload, receipt, done))
        return done.result()

    def close(self):
        self.pending.put(None)
        self.thread.join()

    def run(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("PRAGMA synchronous=FULL")
            while (first := self.pending.get()) is not None:
                batch = [first]
                deadline = first[0] + .001
                stopping = False
                while len(batch) < 64:
                    try:
                        item = self.pending.get(timeout=max(0, deadline-time.monotonic()))
                    except queue.Empty:
                        break
                    if item is None:
                        stopping = True
                        break
                    batch.append(item)
                try:
                    with db:
                        for _, desk, payload, receipt, _ in batch:
                            db.execute("INSERT OR REPLACE INTO session VALUES (?, ?)", (desk, payload))
                            if receipt:
                                op, value = receipt
                                db.execute("INSERT INTO workflow_receipts VALUES (?, ?, ?)", (desk, op, value))
                        self.checkpoint("before_commit")
                    self.checkpoint("after_commit")
                except Exception as exc:
                    for item in batch:
                        item[-1].set_exception(exc)
                else:
                    for item in batch:
                        item[-1].set_result(len(batch))
                if stopping:
                    return
