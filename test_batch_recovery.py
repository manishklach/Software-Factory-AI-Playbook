import unittest

from batch_benchmark import recover


class ReceiptRecoveryTest(unittest.TestCase):
    def test_killed_writer_reconciles_every_receipt(self):
        for phase in ("before_commit", "after_commit", "partial_ack"):
            with self.subTest(phase=phase):
                result = recover(phase)
                self.assertEqual(result["final_rows"], 256)
                self.assertEqual(result["acknowledged_lost"], 0)
                self.assertEqual(result["duplicate_logical_receipts"], 0)
