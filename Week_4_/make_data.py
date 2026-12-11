"""Generate synthetic Nool packaging inventory data for stock.csv."""

from __future__ import annotations

import csv
import random
from pathlib import Path

SEED = 42
OUTPUT_PATH = Path(__file__).parent / "stock.csv"
FIELDNAMES = ["sku", "name", "on_hand", "sold_last_14_days", "lead_time_days"]

TRICKY_ROWS = [
    # 1. on_hand exactly equal to reorder_point (7 == 7.0 -> no reorder)
    {
        "sku": "NOOL-PKG-001",
        "name": "Kraft Mailer Box Medium - صندوق شحن كرافت وسط",
        "on_hand": "7",
        "sold_last_14_days": "7",
        "lead_time_days": "7",
    },
    # 2. Exact equality with non-multiple-of-7 sales (3 == (3 * 14) / 14 -> no reorder)
    {
        "sku": "NOOL-PKG-002",
        "name": "صندوق تغليف هدايا صغير - Small Gift Box",
        "on_hand": "3",
        "sold_last_14_days": "3",
        "lead_time_days": "7",
    },
    # 3. Zero sales with zero stock (never reordered)
    {
        "sku": "NOOL-PKG-003",
        "name": "شريط تغليف لاصق ذهبي - Gold Packing Tape",
        "on_hand": "0",
        "sold_last_14_days": "0",
        "lead_time_days": "5",
    },
    # 4. Daily rate needing rounding up (5 * 30 / 14 = 10.714... -> ceil 11, order 9)
    {
        "sku": "NOOL-PKG-004",
        "name": "أكياس شحن بلاستيك نول - Nool Poly Mailer Large",
        "on_hand": "2",
        "sold_last_14_days": "5",
        "lead_time_days": "7",
    },
    # 5. Negative on_hand (warning with SKU, skipped, exit code 1)
    {
        "sku": "NOOL-PKG-005",
        "name": "رول فقاعات حماية 50م - Bubble Wrap Roll 50m",
        "on_hand": "-3",
        "sold_last_14_days": "14",
        "lead_time_days": "4",
    },
    # 6. Empty lead_time_days (warning with SKU, skipped, exit code 1)
    {
        "sku": "NOOL-PKG-006",
        "name": "ملصقات باركود حرارية - Thermal Shipping Labels",
        "on_hand": "10",
        "sold_last_14_days": "28",
        "lead_time_days": "",
    },
    # 7. High lead time clamp (ceil(30) - 35 = -5 -> clamped to 1)
    {
        "sku": "NOOL-PKG-007",
        "name": "كرتون شحن مزدوج الجدار - Double-Wall Carton XL",
        "on_hand": "35",
        "sold_last_14_days": "14",
        "lead_time_days": "30",
    },
]

SYNTHETIC_CATALOG = [
    "صندوق كرتون صغير - Small Corrugated Box",
    "صندوق كرتون كبير - Large Corrugated Box",
    "أكياس شحن متوسطة - Medium Poly Mailer Bag",
    "أكياس شحن صغيرة - Small Poly Mailer Bag",
    "أظرف مبطنة فقاعات - Padded Bubble Mailer A4",
    "أظرف ورقية مقواة - Rigid Kraft Envelope",
    "شريط لاصق شفاف 48مم - Clear Packing Tape 48mm",
    "شريط لاصق مطبوع نول - Nool Branded Tape",
    "ورق تغليف حشو كرافت - Kraft Void Fill Paper",
    "حبيبات فوم للتغليف - Packing Peanuts Bag",
    "ستريتش فيلم تغليف باليت - Pallet Stretch Wrap",
    "زوايا حماية كرتون - Cardboard Corner Protectors",
    "ملصق قابل للكسر - Fragile Warning Stickers",
    "حافظة بوليصة شحن - Shipping Pouch Sleeves",
    "أكياس قماش نول - Nool Drawstring Cloth Bag",
    "ورق مناديل تغليف أبيض - White Tissue Wrapping Paper",
    "صندوق زجاجات محمي - Bottle Protective Box",
    "أختام أمان بلاستيك - Tamper Evident Seals",
    "خيط ربط كرافت - Kraft Packaging Twine",
    "عبوة جيل سيليكا - Silica Gel Desiccant Pack",
    "صندوق إلكترونيات مبطن - Foam-Lined Tech Box",
    "ملصق شحن مقاوم للماء - Waterproof Shipping Label",
    "شنطة ورقية بمقبض - Kraft Paper Carry Bag",
]


def build_rows(seed: int = SEED) -> list[dict[str, str]]:
    """Return 30 deterministic stock rows including all tricky cases."""
    rng = random.Random(seed)
    rows = [dict(row) for row in TRICKY_ROWS]
    for idx, product_name in enumerate(SYNTHETIC_CATALOG, start=len(TRICKY_ROWS) + 1):
        sold = rng.choice([0, 4, 7, 10, 14, 21, 28, 35, 42, 56])
        lead_time = rng.randint(2, 12)
        on_hand = rng.randint(0, 60)
        rows.append(
            {
                "sku": f"NOOL-PKG-{idx:03d}",
                "name": product_name,
                "on_hand": str(on_hand),
                "sold_last_14_days": str(sold),
                "lead_time_days": str(lead_time),
            }
        )
    return rows


def write_stock_csv(output_path: Path = OUTPUT_PATH, seed: int = SEED) -> Path:
    """Write stock rows to a UTF-8 CSV file."""
    rows = build_rows(seed=seed)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)
    return output_path


if __name__ == "__main__":
    written = write_stock_csv()
    print(f"Generated {written} with {len(build_rows())} rows.")
