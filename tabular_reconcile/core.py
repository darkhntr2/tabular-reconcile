"""Compare two CSV tables without uploading the input data."""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from typing import Iterable


class ReconcileError(ValueError):
    """Invalid input or configuration."""


def _read(path: str | Path, delimiter: str) -> tuple[list[str], list[tuple[int, dict[str, str]]]]:
    try:
        with Path(path).open(encoding="utf-8-sig", newline="") as file:
            reader = csv.reader(file, delimiter=delimiter, strict=True)
            headers = next(reader, None)
            if not headers or any(not h.strip() for h in headers):
                raise ReconcileError(f"{path}: missing or blank header")
            if len(set(headers)) != len(headers):
                raise ReconcileError(f"{path}: duplicate header names")
            rows = []
            for row in reader:
                line = reader.line_num
                if not row:
                    continue
                if len(row) != len(headers):
                    raise ReconcileError(f"{path}: invalid field count at line {line}")
                rows.append((line, dict(zip(headers, row))))
            return headers, rows
    except (OSError, UnicodeError, csv.Error) as exc:
        raise ReconcileError(f"Cannot read {path}: {exc}") from exc


def _normalize(value: str, trim: bool, ignore_case: bool) -> str:
    if trim:
        value = value.strip()
    if ignore_case:
        value = value.casefold()
    return value


def reconcile(
    left: str | Path,
    right: str | Path,
    *,
    keys: Iterable[str],
    columns: Iterable[str] | None = None,
    trim: bool = False,
    ignore_case: bool = False,
    delimiter: str = ",",
    include_values: bool = False,
) -> dict:
    """Return structured counts and differences; never pair duplicate keys."""
    keys = list(keys)
    if not keys or len(set(keys)) != len(keys) or any(not k for k in keys):
        raise ReconcileError("Provide one or more distinct, nonempty key columns")
    if len(delimiter) != 1 or delimiter in '\r\n':
        raise ReconcileError("Delimiter must be one non-newline character")
    lh, lrows = _read(left, delimiter)
    rh, rrows = _read(right, delimiter)
    shared = set(lh) & set(rh)
    if not set(keys) <= shared:
        raise ReconcileError(f"Missing key columns: {', '.join(sorted(set(keys) - shared))}")
    cols = list(columns) if columns is not None else [c for c in lh if c in shared and c not in keys]
    if len(set(cols)) != len(cols) or not set(cols) <= shared or set(cols) & set(keys):
        raise ReconcileError("Compared columns must be unique, shared, and not key columns")

    def index(rows):
        indexed = defaultdict(list)
        missing = []
        for line, row in rows:
            key = tuple(_normalize(row[c], trim, ignore_case) for c in keys)
            if any(not value.strip() for value in key):
                missing.append({"line": line})
            else:
                indexed[key].append((line, row))
        return indexed, missing

    li, le = index(lrows)
    ri, re = index(rrows)
    differences = []
    matched = 0
    for key in sorted(li.keys() | ri.keys()):
        l = li.get(key, [])
        r = ri.get(key, [])
        item = {"left_lines": [x[0] for x in l], "right_lines": [x[0] for x in r]}
        if include_values:
            item["key"] = list(key)
        if len(l) > 1 or len(r) > 1:
            differences.append({"status": "duplicate_key", **item})
        elif not l:
            differences.append({"status": "right_only", **item})
        elif not r:
            differences.append({"status": "left_only", **item})
        else:
            changed = []
            for col in cols:
                lv, rv = l[0][1][col], r[0][1][col]
                if _normalize(lv, trim, ignore_case) != _normalize(rv, trim, ignore_case):
                    entry = {"column": col}
                    if include_values:
                        entry.update(left=lv, right=rv)
                    changed.append(entry)
            if changed:
                differences.append({"status": "changed", **item, "fields": changed})
            else:
                matched += 1
    for row in le:
        differences.append({"status": "blank_key", "left_lines": [row["line"]], "right_lines": []})
    for row in re:
        differences.append({"status": "blank_key", "left_lines": [], "right_lines": [row["line"]]})
    schema = {"left_only_columns": sorted(set(lh) - set(rh)), "right_only_columns": sorted(set(rh) - set(lh))}
    summary = {"left_rows": len(lrows), "right_rows": len(rrows), "matched_keys": matched}
    for status in ("changed", "left_only", "right_only", "duplicate_key", "blank_key"):
        summary[status] = sum(d["status"] == status for d in differences)
    return {
        "summary": summary,
        "key_columns": keys,
        "compared_columns": cols,
        "schema": schema,
        "differences": differences,
        "equal": not differences and not any(schema.values()),
    }
