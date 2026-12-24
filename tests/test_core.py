"""窥管算子行为测试。"""

import unittest
from kuiguan.core import KuiguanScope, KuiguanError


class TestKuiguan(unittest.TestCase):
    def setUp(self):
        self.now = [0.0]
        self.scope = KuiguanScope(clock=lambda: self.now[0])
        self.scope.add_probe("心跳", lambda: "跳")
        self.scope.add_probe("坏针", lambda: 1 / 0)

    def test_observe_records_all(self):
        records = self.scope.observe()
        self.assertEqual(len(records), 2)
        by_name = {r["probe"]: r for r in records}
        self.assertTrue(by_name["心跳"]["ok"])
        self.assertFalse(by_name["坏针"]["ok"])
        self.assertIn("division", by_name["坏针"]["error"])

    def test_failures_lists_latest(self):
        self.scope.observe()
        self.scope.probes["坏针"] = lambda: "修好了"
        self.scope.observe()
        self.assertEqual(self.scope.failures(), [])

    def test_duplicate_probe_rejected(self):
        with self.assertRaises(KuiguanError):
            self.scope.add_probe("心跳", lambda: "再跳")

    def test_timing_recorded(self):
        self.scope.probes["慢针"] = lambda: self.now.__setitem__(0, 5) or "慢"
        records = self.scope.observe()
        slow = [r for r in records if r["probe"] == "慢针"][0]
        self.assertEqual(slow["elapsed"], 5.0)


if __name__ == "__main__":
    unittest.main()
