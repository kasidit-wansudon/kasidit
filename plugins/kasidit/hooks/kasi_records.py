"""Shared validation for routing history, including rows from older installs."""
import json
import re


def valid_route(row):
    return (isinstance(row, dict)
            and isinstance(row.get("kind"), str)
            and re.fullmatch(r"[\w.-]+", row["kind"]) is not None
            and row.get("mode_used") in ("router", "lite", "full", "ultra")
            and row.get("outcome") in ("pass", "fail", "partial")
            and type(row.get("turns")) is int and 0 < row["turns"] <= 2**63 - 1)


def records(stream):
    for line in stream:
        try:
            row = json.loads(line)
        except (ValueError, RecursionError):
            continue
        if isinstance(row, dict):
            yield row
