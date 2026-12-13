import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from main import add, totals


class LedgerTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "ledger.jsonl"

    def test_exact_category_totals(self):
        for amount in ("0.10", "0.20"):
            add(self.file, "Food", amount, "2026-01-03")
        add(self.file, "Travel", "4", "2026-01-13")
        self.assertEqual(totals(self.file, "2026-01"), {"Food": Decimal("0.30"), "Travel": 4})

    def test_month_filter(self):
        add(self.file, "Food", "2.50", "2026-02-01")
        self.assertEqual(totals(self.file, "2026-01"), {})

    def test_invalid_inputs_never_write(self):
        for value in ("-1", "1.009", "oops", "NaN"):
            with self.assertRaises(ValueError):
                add(self.file, "Food", value, "2026-01-01")
        self.assertFalse(self.file.exists())


if __name__ == "__main__":
    unittest.main()
