import importlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

module_name = sys.argv[1] if len(sys.argv) > 1 else "report_fixed"
module = importlib.import_module(module_name)
sys.argv = [sys.argv[0]]


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "orders.txt"
        self.path.write_text("anna,100\nbob,50\n\nanna,700\nkate,300\nbob,30\n", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_build_report_reusable_input(self):
        report = module.build_report(self.path, ["anna", "bob", "kate"], [500, 10])
        self.assertEqual(report["orders"], 5)
        self.assertEqual(report["totals"], {"anna": 800.0, "bob": 80.0, "kate": 300.0})

    def test_unsorted_users_are_accumulated(self):
        self.assertEqual(module.totals_by_user([["anna", "100"], ["bob", "50"], ["anna", "700"]]),
                         {"anna": 800.0, "bob": 50.0})

    def test_malformed_order_does_not_crash_totals(self):
        self.assertEqual(module.totals_by_user([["anna"], ["bob", "5", "extra"], ["kate", "2"]]),
                         {"kate": 2.0})

    def test_has_large_checks_contents(self):
        self.assertFalse(module.has_large_orders([["anna", "10"], ["bob", "1000"]]))
        self.assertTrue(module.has_large_orders([["anna", "1000.01"]]))

    def test_missing_vip_limit_is_excluded_from_report(self):
        self.assertEqual(module.vip_over_limit({"anna": 800, "bob": 80, "kate": 300},
                                               ["anna", "bob"], [500, 10]),
                         ["anna", "bob"])

    def test_mismatched_vip_inputs_are_reported(self):
        with self.assertRaises(ValueError):
            module.vip_over_limit({"anna": 700}, ["anna"], [])

    def test_last_orders_does_not_read_all_lines_at_once(self):
        class IterOnlyFile:
            def __enter__(self):
                return iter(["first\n", "middle\n", "last\n"])

            def __exit__(self, *args):
                return False

        with patch.object(module, "open", create=True, return_value=IterOnlyFile()):
            self.assertEqual(module.last_orders("unused", 2), ["middle", "last"])

    def test_zero_last_orders_is_empty(self):
        self.assertEqual(module.last_orders(self.path, 0), [])


if __name__ == "__main__":
    unittest.main()
