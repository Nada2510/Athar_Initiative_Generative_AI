# SPEC: Nool Packaging Stock Reorder Alert (`reorder_alert.py`)

## Purpose
Read Nool's packaging inventory snapshot from `stock.csv` and report which packaging products need to be reordered and how many units to order.

## Inputs and Outputs
- **Input**: A UTF-8 CSV file (default: `stock.csv`, or passed via `--input <path>` / positional `<path>`) with header columns:
  `sku,name,on_hand,sold_last_14_days,lead_time_days`
- **CLI**: When both `--input <path>` and positional `<path>` are supplied, `--input <path>` takes precedence. If neither is supplied, use `stock.csv`.
- **Standard Output (`stdout`)**:
  - One line per product that needs reordering, showing `sku`, `name`, `on_hand`, `reorder_point`, and `order_qty` (e.g., `PKG-001 | Kraft Mailer Box (Medium) | on_hand=4 | reorder_point=10.00 | order_qty=26`).
  - If no valid products need reordering, print `No products need reordering.`
  - Display `reorder_point` with exactly two decimal places.
- **Standard Error (`stderr`)**:
  - A clear warning line containing the product's `sku` for any row with a missing, non-numeric, negative, or non-finite numeric field (`on_hand`, `sold_last_14_days`, `lead_time_days`) or with a missing `sku`.
- **Exit Code**:
  - `0` when all rows are valid.
  - `1` when one or more rows had missing, non-numeric, or negative numbers (valid rows are still processed and printed).
  - Return `1` for a missing input file or missing required CSV header columns.

## Rules (with Numbers)
1. **Daily sales rate**: `daily_rate = sold_last_14_days / 14`
2. **Reorder point**: `reorder_point = daily_rate * (lead_time_days + 7)` (includes 7 safety days)
3. **Reorder trigger**: Reorder **only** when `on_hand < reorder_point`. If `on_hand == reorder_point`, do **not** reorder.
4. **Zero-sales rule**: A product with `sold_last_14_days == 0` is **never** reordered, even if `on_hand == 0`.
5. **Quantity to order**:
   `order_qty = max(1, ceil(daily_rate * 30) - on_hand)`
   (`daily_rate * 30` rounded up to a whole unit, minus `on_hand`, with a minimum of `1`).
6. **Bad rows**: If `sku` is empty/missing, or if `on_hand`, `sold_last_14_days`, or `lead_time_days` is empty/missing, non-numeric, negative, or non-finite, print a warning mentioning the available SKU or `<unknown>` to `stderr`, skip the row, continue processing the remaining rows, and exit with code `1`.
7. **Text encoding & arithmetic**: Read CSV files as UTF-8 with BOM support (`utf-8-sig`) so Arabic product names and Excel-exported UTF-8 CSVs work on Windows. Use exact `Decimal` arithmetic (never `float`).

## Edge Cases
1. **Boundary equality**: `on_hand == reorder_point` must NOT trigger a reorder. Exact multiplication before division `(sold_last_14_days * (lead_time_days + 7)) / 14` avoids repeating-decimal drift when `sold_last_14_days` is not divisible by 14.
2. **Zero sales with zero stock**: `sold_last_14_days = 0`, `on_hand = 0` must NOT trigger a reorder.
3. **Fractional daily rate rounding up**: `sold_last_14_days = 5` gives `daily_rate * 30 = 150 / 14 = 10.714...`, which must round up (`ceil`) to `11` before subtracting `on_hand`.
4. **High lead time clamp**: When `lead_time_days` is large (e.g., `30`), `reorder_point` covers `37` days while target stock covers `30` days, so `ceil(daily_rate * 30) - on_hand` can be `<= 0` and must clamp to `1`.
5. **Invalid / negative rows**: Negative `on_hand` or empty `lead_time_days` prints a warning with `sku`, skips only that row, processes the rest, and exits with code `1`.

## Verification Checks (Input -> Expected Output)
1. `sku=PKG-01, on_hand=4, sold_last_14_days=14, lead_time_days=3`
   -> `daily_rate = 1`, `reorder_point = 10`, `4 < 10` -> **Reorder `26` units** (`ceil(30) - 4`).
2. `sku=PKG-02, on_hand=7, sold_last_14_days=7, lead_time_days=7`
   -> `daily_rate = 0.5`, `reorder_point = 7.0`, `7 == 7.0` -> **No reorder**.
3. `sku=PKG-03, on_hand=0, sold_last_14_days=0, lead_time_days=5`
   -> Zero sales -> **No reorder**.
4. `sku=PKG-04, on_hand=2, sold_last_14_days=5, lead_time_days=7`
   -> `reorder_point = (5 * 14) / 14 = 5`, `2 < 5`; `ceil(5 * 30 / 14) = ceil(10.714...) = 11` -> **Reorder `9` units** (`11 - 2`).
5. `sku=PKG-05, on_hand=35, sold_last_14_days=14, lead_time_days=30`
   -> `reorder_point = 37`, `35 < 37`; `30 - 35 = -5` clamped to minimum -> **Reorder `1` unit**.
6. `sku=PKG-06, on_hand=-3, sold_last_14_days=10, lead_time_days=4` and `sku=PKG-07, on_hand=2, sold_last_14_days=10, lead_time_days=""`
   -> **Warnings printed with `PKG-06` and `PKG-07`, both skipped, exit code `1`**.
