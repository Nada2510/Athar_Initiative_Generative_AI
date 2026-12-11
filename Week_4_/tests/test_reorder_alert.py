"""Tests for Nool packaging stock reorder alert."""

from __future__ import annotations

import io
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from make_data import build_rows
from reorder_alert import evaluate_row, main, process_csv


class TestEvaluateRow(unittest.TestCase):
    """Unit tests matching SPEC.md verification checks."""

    def test_check_1_standard_reorder(self) -> None:
        alert = evaluate_row(
            {
                "sku": "PKG-01",
                "name": "Mailer Box",
                "on_hand": "4",
                "sold_last_14_days": "14",
                "lead_time_days": "3",
            }
        )
        self.assertIsNotNone(alert)
        assert alert is not None
        self.assertEqual(alert.order_qty, 26)
        self.assertEqual(alert.reorder_point, Decimal("10"))

    def test_check_2_exact_equal_to_reorder_point_no_reorder(self) -> None:
        alert = evaluate_row(
            {
                "sku": "PKG-02",
                "name": "Small Box",
                "on_hand": "7",
                "sold_last_14_days": "7",
                "lead_time_days": "7",
            }
        )
        self.assertIsNone(alert)

    def test_exact_equal_non_multiple_of_7_no_reorder(self) -> None:
        alert = evaluate_row(
            {
                "sku": "NOOL-PKG-002",
                "name": "صندوق تغليف هدايا صغير",
                "on_hand": "3",
                "sold_last_14_days": "3",
                "lead_time_days": "7",
            }
        )
        self.assertIsNone(alert)

    def test_check_3_zero_sales_never_reordered(self) -> None:
        alert = evaluate_row(
            {
                "sku": "PKG-03",
                "name": "Tape",
                "on_hand": "0",
                "sold_last_14_days": "0",
                "lead_time_days": "5",
            }
        )
        self.assertIsNone(alert)

    def test_check_4_daily_rate_rounds_up_to_whole_unit(self) -> None:
        alert = evaluate_row(
            {
                "sku": "PKG-04",
                "name": "Poly Mailer",
                "on_hand": "2",
                "sold_last_14_days": "5",
                "lead_time_days": "7",
            }
        )
        self.assertIsNotNone(alert)
        assert alert is not None
        self.assertEqual(alert.order_qty, 9)

    def test_check_5_high_lead_time_clamps_to_at_least_one(self) -> None:
        alert = evaluate_row(
            {
                "sku": "PKG-05",
                "name": "XL Carton",
                "on_hand": "35",
                "sold_last_14_days": "14",
                "lead_time_days": "30",
            }
        )
        self.assertIsNotNone(alert)
        assert alert is not None
        self.assertEqual(alert.order_qty, 1)

    def test_check_6_negative_and_missing_values_raise(self) -> None:
        with self.assertRaises(ValueError):
            evaluate_row(
                {
                    "sku": "PKG-06",
                    "name": "Bubble Wrap",
                    "on_hand": "-3",
                    "sold_last_14_days": "10",
                    "lead_time_days": "4",
                }
            )
        with self.assertRaises(ValueError):
            evaluate_row(
                {
                    "sku": "PKG-07",
                    "name": "Labels",
                    "on_hand": "2",
                    "sold_last_14_days": "10",
                    "lead_time_days": "",
                }
            )
        with self.assertRaises(ValueError):
            evaluate_row(
                {
                    "sku": "PKG-08",
                    "name": "Twine",
                    "on_hand": "abc",
                    "sold_last_14_days": "10",
                    "lead_time_days": "4",
                }
            )


class TestCsvAndCli(unittest.TestCase):
    """Integration tests for CSV BOM/UTF-8, warnings, exit codes, and stock.csv."""

    def test_utf8_bom_and_bad_rows_exit_code_1(self) -> None:
        csv_content = (
            "sku,name,on_hand,sold_last_14_days,lead_time_days\n"
            "PKG-AR,صندوق شحن كرافت,4,14,3\n"
            "PKG-NEG,رول فقاعات,-1,10,4\n"
            "PKG-EMPTY,ملصقات,5,10,\n"
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "bom_stock.csv"
            path.write_bytes(b"\xef\xbb\xbf" + csv_content.encode("utf-8"))

            out, err = io.StringIO(), io.StringIO()
            code = process_csv(path, out=out, err=err)

        self.assertEqual(code, 1)
        self.assertIn("PKG-AR", out.getvalue())
        self.assertIn("صندوق شحن كرافت", out.getvalue())
        self.assertIn("order_qty=26", out.getvalue())
        self.assertIn("PKG-NEG", err.getvalue())
        self.assertIn("PKG-EMPTY", err.getvalue())

    def test_header_only_csv_returns_0(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "empty.csv"
            path.write_text(
                "sku,name,on_hand,sold_last_14_days,lead_time_days\n",
                encoding="utf-8",
            )
            out, err = io.StringIO(), io.StringIO()
            code = process_csv(path, out=out, err=err)

        self.assertEqual(code, 0)
        self.assertIn("No products need reordering.", out.getvalue())
        self.assertEqual(err.getvalue(), "")

    def test_generated_stock_csv_end_to_end(self) -> None:
        stock_path = Path(__file__).resolve().parent.parent / "stock.csv"
        out, err = io.StringIO(), io.StringIO()
        code = process_csv(stock_path, out=out, err=err)

        output = out.getvalue()
        warnings = err.getvalue()
        self.assertEqual(code, 1)
        self.assertNotIn("NOOL-PKG-001", output)
        self.assertNotIn("NOOL-PKG-002", output)
        self.assertNotIn("NOOL-PKG-003", output)
        self.assertIn("NOOL-PKG-004", output)
        self.assertIn("order_qty=9", output)
        self.assertIn("NOOL-PKG-007", output)
        self.assertIn("order_qty=1", output)
        self.assertIn("NOOL-PKG-005", warnings)
        self.assertIn("NOOL-PKG-006", warnings)

    def test_make_data_is_deterministic(self) -> None:
        self.assertEqual(build_rows(42), build_rows(42))

    def test_cli_missing_file_returns_1(self) -> None:
        code = main(["nonexistent_stock_file.csv"])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
