import unittest
from unittest.mock import patch
from conformance import OpaqueTarget, suite


class ConformanceTest(unittest.TestCase):
    def test_bundled_profiles(self):
        for profile in ("lookup","opaque"):
            self.assertEqual([r["id"] for r in suite(profile) if not r["passed"]], [])

    def test_double_effect_is_detected(self):
        original = OpaqueTarget.apply
        def faulty(target, key, action):
            original(target,key,action)
            return original(target,key,action)
        with patch.object(OpaqueTarget,"apply",faulty):
            results = {r["id"]:r for r in suite("opaque")}
        self.assertFalse(results["lost-ack"]["passed"])
