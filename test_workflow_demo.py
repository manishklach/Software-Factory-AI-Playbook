import json
import unittest
from dataclasses import replace
from pathlib import Path

from workflow_demo import MockQueue, OPERATOR, REVIEWER, propose, retrieve


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        data = json.loads(Path(__file__).with_name("demo_fixture.json").read_text())
        self.docs = data["documents"]
        self.queue = MockQueue(data["case"])
        self.proposal = propose(self.queue.case, self.docs, OPERATOR)

    def test_restricted_and_foreign_documents_cannot_ground_answer(self):
        self.assertIsNone(retrieve(self.docs[1:], self.queue.case, OPERATOR))
        with self.assertRaises(PermissionError):
            retrieve(self.docs, self.queue.case, replace(OPERATOR, tenant="south"))

    def test_agent_cannot_approve_and_rejection_leaves_queue_alone(self):
        with self.assertRaises(PermissionError):
            self.queue.apply_review(self.proposal, OPERATOR, self.docs, True)
        self.queue.apply_review(self.proposal, REVIEWER, self.docs, False)
        self.assertEqual(self.queue.case["queue"], "intake")

    def test_stale_source_and_target_block_write(self):
        self.docs[0]["version"] += 1
        with self.assertRaises(ValueError):
            self.queue.apply_review(self.proposal, REVIEWER, self.docs, True)
        self.docs[0]["version"] -= 1
        self.queue.case["version"] += 1
        with self.assertRaises(ValueError):
            self.queue.apply_review(self.proposal, REVIEWER, self.docs, True)
        self.assertFalse(self.queue.receipts)

    def test_repeated_delivery_returns_original_receipt(self):
        args = (self.proposal, REVIEWER, self.docs, True)
        first = self.queue.apply_review(*args)
        self.assertEqual(self.queue.apply_review(*args), first)
        self.assertEqual((self.queue.case["queue"], self.queue.case["version"]), ("specialist", 2))
