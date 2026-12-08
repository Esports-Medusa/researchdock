"""Read-only artifact checks for a stopped task; no state/ownership authority."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import sys

FILES = {"summary.json", "summary.csv", "_SUCCESS.json"}
FIELDS = ["group", "count", "mean", "min", "max"]


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def validate_output(directory, exit_code):
    """Return verified hashes; caller must supply a trusted exit observation.

    Call only after termination, with output no longer writable by its producer.
    Hashes prove consistency, not authenticity or current attempt ownership.
    """
    if type(exit_code) is not int or exit_code != 0:
        raise ValueError("successful observed process exit required")
    directory = Path(directory)
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("ordinary output directory required")
    entries = list(directory.iterdir())
    if {entry.name for entry in entries} != FILES:
        raise ValueError("missing or residual output files")
    if any(entry.is_symlink() or not entry.is_file() for entry in entries):
        raise ValueError("ordinary artifact files required")
    data = {entry.name: entry.read_bytes() for entry in entries}
    return validate_data(data, exit_code)


def validate_data(data, exit_code):
    """Validate an already captured snapshot; return hashes of those exact bytes."""
    if type(exit_code) is not int or exit_code != 0 or set(data) != FILES:
        raise ValueError('successful exit and exact artifact set required')
    hashes = {name: hashlib.sha256(data[name]).hexdigest() for name in ("summary.json", "summary.csv")}
    marker = json.loads(data["_SUCCESS.json"].decode("utf-8"), object_pairs_hook=unique_object)
    if (not isinstance(marker, dict) or type(marker.get("schema_version")) is not int
            or marker != {"schema_version": 1, "sha256": hashes}):
        raise ValueError("invalid completion manifest or digest mismatch")
    summary = json.loads(data["summary.json"].decode("utf-8"), object_pairs_hook=unique_object)
    if not isinstance(summary, dict) or set(summary) != {"groups"}:
        raise ValueError("invalid summary schema")
    rows = summary["groups"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("nonempty groups required")
    names = []
    expected_csv = [FIELDS]
    for row in rows:
        if not isinstance(row, dict) or set(row) != set(FIELDS):
            raise ValueError("invalid group schema")
        if not isinstance(row["group"], str) or not row["group"]:
            raise ValueError("nonempty group name required")
        if type(row["count"]) is not int or row["count"] < 1:
            raise ValueError("positive integer count required")
        for field in ("mean", "min", "max"):
            if type(row[field]) not in (int, float) or not math.isfinite(row[field]):
                raise ValueError("finite numeric statistics required")
        if row["min"] > row["max"]:
            raise ValueError("invalid range")
        names.append(row["group"])
        expected_csv.append([str(row[field]) for field in FIELDS])
    if names != sorted(set(names)):
        raise ValueError("groups must be unique and sorted")
    actual_csv = list(csv.reader(io.StringIO(data["summary.csv"].decode("utf-8"), newline=""), strict=True))
    if actual_csv != expected_csv:
        raise ValueError("CSV/JSON disagreement")
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--exit-code", type=int, required=True)
    args = parser.parse_args()
    try:
        hashes = validate_output(args.output_dir, args.exit_code)
    except (ValueError, OSError, UnicodeError, csv.Error, OverflowError) as exc:
        print(f"artifact validation failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"valid": True, "sha256": hashes}, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
