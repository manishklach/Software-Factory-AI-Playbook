"""Verify the stateful demo across actual process restarts."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent


class RestartTest(unittest.TestCase):
    def start_server(self, database):
        process = subprocess.Popen(
            [sys.executable, "-u", str(ROOT / "web_demo.py"), "--port", "0", "--db", str(database)],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        def stop():
            process.terminate()
            process.wait(timeout=10)
            process.stdout.close()
        self.addCleanup(stop)
        self.url = process.stdout.readline().strip().split()[-1]
        self.page = urlopen(self.url, timeout=10).read().decode()
        return process

    def act(self, action, **fields):
        token = re.search(r'name="token" value="([^"]+)"', self.page)[1]
        data = urlencode(dict(action=action, token=token, **fields)).encode()
        self.page = urlopen(self.url, data, timeout=10).read().decode()

    def test_stale_then_revised_approval_survives_restart(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        database = Path(temporary.name) / "demo.sqlite"
        first = self.start_server(database)
        self.act("propose")
        self.act("switch", user="North reviewer")
        self.act("update")
        self.act("approve")
        self.assertIn("Review blocked", self.page)
        self.assertIn("Mock system writes · 0", self.page)
        self.act("switch", user="North operator")
        self.act("propose")
        first.terminate()
        first.wait(timeout=10)
        second = self.start_server(database)
        self.act("switch", user="North reviewer")
        self.act("approve")
        self.assertIn("ACK-1", self.page)
        second.terminate()
        second.wait(timeout=10)
        self.start_server(database)
        self.assertIn("GUIDE-N v4", self.page)
        self.assertIn("ACK-1", self.page)
        self.assertIn("Mock system writes · 1", self.page)
        self.act("switch", user="South operator")
        self.assertNotIn("Decision history", self.page)
