import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tabular_reconcile import ReconcileError, reconcile


class ReconcileTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.left = Path(self.directory.name) / "left.csv"
        self.right = Path(self.directory.name) / "right.csv"

    def table(self, left, right, header=("id", "value")):
        for path, rows in ((self.left, left), (self.right, right)):
            with path.open("w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(header)
                writer.writerows(rows)

    def compare(self, **extra):
        return reconcile(self.left, self.right, keys=["id"], **extra)

    def test_order_independent(self):
        self.table([("1", "a"), ("2", "b")], [("2", "b"), ("1", "a")])
        self.assertTrue(self.compare()["equal"])

    def test_changed_and_missing(self):
        self.table([("1", "a"), ("2", "b")], [("1", "x"), ("3", "c")])
        result = self.compare()
        for status in ("changed", "left_only", "right_only"):
            self.assertEqual(result["summary"][status], 1)
        self.assertFalse(result["equal"])

    def test_duplicate_never_matches(self):
        self.table([("1", "a"), ("1", "b")], [("1", "a")])
        result = self.compare()
        self.assertEqual(result["summary"]["duplicate_key"], 1)
        self.assertEqual(result["summary"]["matched_keys"], 0)

    def test_blank_key(self):
        self.table([(" ", "x")], [("", "x")])
        self.assertEqual(self.compare()["summary"]["blank_key"], 2)

    def test_no_raw_values_by_default(self):
        self.table([("private-key", "private-old")], [("private-key", "private-new")])
        report = json.dumps(self.compare())
        self.assertNotIn("private-", report)
        self.assertIn("private-old", json.dumps(self.compare(include_values=True)))

    def test_normalization_opt_in(self):
        self.table([(" A ", "hello")], [("a", "HELLO")])
        self.assertFalse(self.compare()["equal"])
        self.assertTrue(self.compare(trim=True, ignore_case=True)["equal"])

    def test_unicode_and_quoted_newline(self):
        self.table([("1", " café,\nहाँ")], [("1", " café,\nहाँ")])
        self.assertTrue(self.compare()["equal"])

    def test_composite_key(self):
        self.table([("1", "a", "x"), ("1", "b", "y")], [("1", "b", "y"), ("1", "a", "x")],
                   header=("id", "sku", "value"))
        self.assertTrue(reconcile(self.left, self.right, keys=["id", "sku"])["equal"])

    def test_schema_mismatch(self):
        self.left.write_text("id,value\n1,a\n")
        self.right.write_text("id,value,extra\n1,a,b\n")
        result = self.compare()
        self.assertEqual(result["schema"]["right_only_columns"], ["extra"])
        self.assertFalse(result["equal"])

    def test_duplicate_headers(self):
        self.left.write_text("id,id\n1,a\n")
        self.right.write_text("id,value\n1,a\n")
        with self.assertRaises(ReconcileError):
            self.compare()

    def test_bad_field_count(self):
        self.left.write_text("id,value\n1\n")
        self.right.write_text("id,value\n1,a\n")
        with self.assertRaises(ReconcileError):
            self.compare()

    def test_missing_key(self):
        self.table([("1", "a")], [("1", "a")], header=("number", "value"))
        with self.assertRaises(ReconcileError):
            self.compare()

    def test_bom(self):
        self.left.write_text("id,value\n1,a\n", encoding="utf-8-sig")
        self.right.write_text("id,value\n1,a\n", encoding="utf-8")
        self.assertTrue(self.compare()["equal"])

    def test_cli_codes_and_no_overwrite(self):
        self.table([("1", "a")], [("1", "b")])
        command = [sys.executable, "-m", "tabular_reconcile", str(self.left), str(self.right), "--key", "id"]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["summary"]["changed"], 1)
        self.assertEqual(subprocess.run(command + ["--output", str(self.left)], capture_output=True).returncode, 2)
        self.assertIn("1,a", self.left.read_text())
        self.table([("1", "a")], [("1", "a")])
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 0)


if __name__ == "__main__":
    unittest.main()
