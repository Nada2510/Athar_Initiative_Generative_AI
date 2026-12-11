# Nool Packaging Stock Reorder Alert

Small Python 3.11+ standard-library module for Nool packaging inventory. It reads a CSV stock snapshot, warns about invalid rows, and reports which SKUs need reordering and how many units to order.

## Requirements
- Python 3.11+ (uses standard library only; no third-party packages required)

## Generate Dataset
```bash
python make_data.py
```
Creates `stock.csv` with 30 deterministic UTF-8 rows (seed `42`), Arabic and English Nool packaging names, and all edge cases from `SPEC.md`.

## Run the Module
```bash
python reorder_alert.py
python reorder_alert.py stock.csv
python reorder_alert.py --input stock.csv
```
- If no path is provided, the module reads `stock.csv`. You can also provide a path positionally or with `--input <path>`. If both are given, `--input` takes precedence.
- Reorder recommendations are printed to `stdout`, including the SKU, product name, on-hand quantity, reorder point, and order quantity. If no products need reordering, it prints `No products need reordering.`
- Rows with a missing SKU or missing, non-numeric, negative, or non-finite numeric values are warned about on `stderr` and skipped. Valid rows are still processed; the command exits with code `1` if any row is invalid, and `0` if all rows are valid.
- A missing input file or required CSV header columns also results in exit code `1`.

## Run the Tests
```bash
python -m unittest discover -s tests -v
```
