# Tabular Reconcile

A small, dependency-free Python tool for reconciling two CSV exports locally. It compares rows by stable keys instead of row position, reports changed fields, missing records, duplicate keys, blank keys, and schema differences, and produces machine-readable JSON.

## Why use it?

When comparing exports from different systems, row order can change and missing or duplicate records can make a naive spreadsheet lookup misleading. This tool refuses to silently pair duplicate keys. It is intended for data quality checks, inventory reconciliation, migration verification, and similar operational workflows.

## Quick start

Requires Python 3.10 or newer.

```sh
python -m tabular_reconcile examples/expected.csv examples/actual.csv --key order_id
```

The fictional example yields two matched keys, one changed key, one left-only key, and one right-only key.

Install locally (optional):

```sh
python -m pip install .
tabular-reconcile examples/expected.csv examples/actual.csv --key order_id
```

### Options

- Repeat `--key` to match a composite key.
- Repeat `--column` to compare selected non-key columns only.
- `--trim` and `--ignore-case` enable explicit string normalization.
- `--delimiter` allows alternative one-character delimiters.
- `--output report.json` creates a new JSON file without overwriting existing files.
- `--include-values` includes key and changed cell values. Use only when appropriate.

Exit codes: **0** identical under the selected comparison, **1** differences found, **2** invalid input or output error.

### Privacy and limits

No network access is needed when running from the source tree; the tool has no telemetry or runtime dependencies. Reports omit raw keys and cell values by default but still reveal header names and source line numbers. Treat reports as potentially sensitive. Do not upload private data to this repository. Numbers and dates are compared as strings; there is no amount tolerance, locale parsing, fuzzy matching, Excel or PDF support. Input is UTF-8 CSV with a header row, and both tables are loaded into memory. Duplicate-key counts are key groups rather than individual row counts. Blank-key counts are individual rows. For multiline records, reported line numbers are the end lines of records.

## Development

```sh
python -m unittest discover -s tests -v
```

The repository includes a GitHub Actions workflow for tests. See [CONTRIBUTING.md](CONTRIBUTING.md) to report a reproducible bug or submit a patch.

## Project status

Initial release (0.1.0). Adoption and usage metrics have not been established. Future work may add streaming/indexed comparison and numeric/date normalization based on real user feedback.

Licensed under the [MIT License](LICENSE).
