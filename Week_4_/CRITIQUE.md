# Code Critique — Nool Stock Reorder Alert

> Evidence below is based on the tests and commands actually run in this workspace. The initial implementation is commit `e0291f071c7ca0f6ad90881da6186458c9de84b8`. Personal reflection at the end is a draft; rewrite it to match your own experience.

## 1. What Copilot Got Right

1. **Boundary and reorder calculations**
   - **Evidence:** Ran `python -m unittest discover -s tests -v` against the initial implementation.
   - **Observed result:** All 12 tests passed, including exact equality, zero sales, fractional sales-rate rounding, and minimum order quantity.
2. **UTF-8 BOM, Arabic text, and invalid-row handling**
   - **Evidence:** The same test run passed `test_utf8_bom_and_bad_rows_exit_code_1`. Ran `python reorder_alert.py stock.csv`.
   - **Observed result:** Arabic product names were printed; warnings identified `NOOL-PKG-005` and `NOOL-PKG-006`; valid reorder rows were still processed; the command exited with code `1`.

## 2. What Copilot Got Wrong

| Field | Problem 1 (Logic discrepancy) | Problem 2 | Problem 3 (Silent boundary bug) |
|-------|-------------------------------|-----------|----------------------------------|
| **Problem** | Fractional `on_hand` is accepted, but the code rounds up after subtracting it. This differs from the specified formula, which rounds the 30-day target first and then subtracts `on_hand`. | The documented `--input <path>` option was not implemented. | Decimal multiplication in the boundary comparison uses the active precision and can round distinct values to equality, suppressing a required reorder. |
| **Code** | `reorder_alert.py`, `evaluate_row()`; initial commit `e0291f071c7ca0f6ad90881da6186458c9de84b8` | `reorder_alert.py`, `main()`; initial commit `e0291f071c7ca0f6ad90881da6186458c9de84b8` | `reorder_alert.py`, `evaluate_row()`; initial commit `e0291f071c7ca0f6ad90881da6186458c9de84b8` |
| **Input that showed it** | `on_hand=0.5`, `sold_last_14_days=14`, `lead_time_days=3` | `python reorder_alert.py --input stock.csv` | `on_hand=10000000000000000000000000000`, `sold_last_14_days=20000000000000000000000000001`, `lead_time_days=0` |
| **Expected vs got** | The written formula gives `max(1, ceil(30) - 0.5) = 29.5`; the implementation returns `order_qty=30`. This also reveals that the spec should clarify whether stock and order quantities must be whole units. | Expected the named option to be accepted; got `unrecognized arguments: --input`. | Exact reorder point is `on_hand + 0.5`, so the product must be reordered; `evaluate_row()` returned `None`. |
| **How I found it** | Ran `evaluate_row()` with the input above; it returned `order_qty=30`. | Ran the command directly; verified the parser error. | Ran `evaluate_row()` with the large values above; it returned `None` because the comparison rounded the two products to equality. |
| **Why it matters for Nool** | Fractional stock can produce a different replenishment quantity; the intended whole-unit policy must be explicit. | Users cannot use an input option promised by the spec. | The spec requires exact Decimal arithmetic and a strict `<` trigger; a valid input can incorrectly suppress an alert. |

**Additional verified generator issue:** In the initial `make_data.py` implementation (`11292d0981a634e7449a3f912423d760e55acb6a`), `rows = list(TRICKY_ROWS)` copied only the list, not its dictionaries. I changed a value in one result from `build_rows()` and the next call returned that mutated value instead of the original deterministic data. The generator now copies each row dictionary before returning it.

## 3. What You Had to Change

| # | Change | Why (problem no.) | How I checked it | Commit |
|---|--------|-------------------|------------------|--------|
| 1 | Added `--input <path>` support while retaining the positional path and default `stock.csv`. | 2 | Ran `python reorder_alert.py --input stock.csv` and `python reorder_alert.py stock.csv`; both processed the file and returned `1` for its intentionally invalid rows. | Uncommitted in this workspace |
| 2 | Changed the missing-SKU error to include `SKU <unknown>`. | Clarified bad-row warning behavior | Evaluated a row with an empty SKU; the warning displayed `SKU <unknown>: missing 'sku' in row`. | Uncommitted in this workspace |
| 3 | Clarified the CLI precedence, output formatting, and invalid-row behavior in `SPEC.md`; updated usage and error behavior in `README.md`. | 2 and documentation consistency | Reviewed both documents against the implementation and verified the documented CLI commands. | Uncommitted in this workspace |
| 4 | Copy each tricky-row dictionary in `build_rows()` so callers cannot mutate the module's source data through a returned result. | Generator state was not isolated | Mutated one returned row, then confirmed a later call retained the original value; confirmed 30 rows and same-seed equality. | Uncommitted in this workspace |

**Still to fix or decide:** Problems 1 and 3 have not been changed. Decide whether fractional `on_hand` is valid and clarify its quantity rule. The boundary comparison also needs arithmetic that preserves exactness for accepted numeric values.

## 4. Reflection

Draft — rewrite these lines in your own words before submitting:

I would trust Copilot to implement the ordinary reorder calculations when the requirements are explicit and tests cover the edge cases. I would not assume every documented command-line option is implemented without trying it. I would verify outputs and exit codes with both automated tests and direct command runs. One instruction I would add is: “Implement and test every CLI option named in the specification, and define whether inventory quantities may be fractional.”
