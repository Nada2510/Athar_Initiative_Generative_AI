"""Nool packaging stock reorder alert CLI and calculator."""

from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_HALF_UP
from pathlib import Path
from typing import TextIO

SALES_WINDOW_DAYS = Decimal("14")
SAFETY_DAYS = Decimal("7")
TARGET_DAYS = Decimal("30")
REQUIRED_COLUMNS = ("sku", "name", "on_hand", "sold_last_14_days", "lead_time_days")


@dataclass(frozen=True, slots=True)
class ReorderAlert:
    """Computed reorder recommendation for a single SKU."""

    sku: str
    name: str
    on_hand: Decimal
    reorder_point: Decimal
    order_qty: int


def _parse_non_negative(raw: str | None, field: str, sku: str) -> Decimal:
    text = (raw or "").strip()
    if not text:
        raise ValueError(f"SKU {sku}: missing '{field}'")
    try:
        value = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"SKU {sku}: invalid '{field}' value {text!r}") from exc
    if not value.is_finite() or value < 0:
        raise ValueError(f"SKU {sku}: negative or non-finite '{field}' value {text!r}")
    return value


def evaluate_row(row: dict[str, str]) -> ReorderAlert | None:
    """Evaluate a CSV row and return a ReorderAlert if reorder is needed."""
    sku = (row.get("sku") or "").strip() or "<unknown>"
    if sku == "<unknown>":
        raise ValueError("SKU <unknown>: missing 'sku' in row")
    name = (row.get("name") or "").strip()

    on_hand = _parse_non_negative(row.get("on_hand"), "on_hand", sku)
    sold = _parse_non_negative(row.get("sold_last_14_days"), "sold_last_14_days", sku)
    lead_time = _parse_non_negative(row.get("lead_time_days"), "lead_time_days", sku)

    if sold == 0:
        return None

    # Compare before dividing so repeating decimals never cause false triggers.
    if on_hand * SALES_WINDOW_DAYS >= sold * (lead_time + SAFETY_DAYS):
        return None

    reorder_point = ((sold * (lead_time + SAFETY_DAYS)) / SALES_WINDOW_DAYS).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    target_units = ((sold * TARGET_DAYS) / SALES_WINDOW_DAYS).to_integral_value(
        rounding=ROUND_CEILING
    )
    order_qty = max(1, int((target_units - on_hand).to_integral_value(rounding=ROUND_CEILING)))
    return ReorderAlert(
        sku=sku,
        name=name,
        on_hand=on_hand,
        reorder_point=reorder_point,
        order_qty=order_qty,
    )


def process_csv(csv_path: Path, out: TextIO = sys.stdout, err: TextIO = sys.stderr) -> int:
    """Read stock CSV, print reorder alerts, warn on bad rows, and return exit code."""
    if not csv_path.is_file():
        print(f"Error: file not found: {csv_path}", file=err)
        return 1

    has_errors = False
    alerts: list[ReorderAlert] = []

    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or any(col not in reader.fieldnames for col in REQUIRED_COLUMNS):
            print(f"Error: CSV must include columns {', '.join(REQUIRED_COLUMNS)}", file=err)
            return 1

        for row_num, row in enumerate(reader, start=2):
            try:
                alert = evaluate_row(row)
            except ValueError as exc:
                print(f"Warning (row {row_num}): {exc}", file=err)
                has_errors = True
                continue
            if alert is not None:
                alerts.append(alert)

    if not alerts:
        print("No products need reordering.", file=out)
    else:
        for alert in alerts:
            print(
                f"{alert.sku} | {alert.name} | on_hand={alert.on_hand} | "
                f"reorder_point={alert.reorder_point} | order_qty={alert.order_qty}",
                file=out,
            )

    return 1 if has_errors else 0


def _configure_utf8_streams() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    _configure_utf8_streams()
    parser = argparse.ArgumentParser(description="Nool packaging stock reorder alert.")
    parser.add_argument(
        "csv_path",
        nargs="?",
        help="Positional path to stock CSV",
    )
    parser.add_argument("--input", dest="input_path", help="Path to stock CSV")
    args = parser.parse_args(argv)
    csv_path = args.input_path or args.csv_path or "stock.csv"
    return process_csv(Path(csv_path))


if __name__ == "__main__":
    raise SystemExit(main())
