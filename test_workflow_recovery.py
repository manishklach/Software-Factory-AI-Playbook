import unittest

from workflow_load import crash


class WorkflowRecoveryTest(unittest.TestCase):
    def test_http_approvals_survive_process_kill(self):
        for phase in ("before_commit", "after_commit", "after_http_ack"):
            with self.subTest(phase=phase):
                self.assertEqual(crash(phase)["final_unique"], 40)
