"""Standalone statistics task, adapted from the reviewed public B1 seed.

The benchmark stays unchanged. Consumers require a successful exit and a
valid _SUCCESS.json manifest; two summary files alone do not prove completion.
"""
import argparse
import csv
import io
import json
import hashlib
import math
import os
from pathlib import Path
import sys
import tempfile


def summaries(source):
    groups = {}
    with source.open(encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle, strict=True)
        if next(reader, None) != ["group", "value"]:
            raise ValueError("expected group,value header")
        for row in reader:
            if len(row) != 2 or not row[0] or not row[1]:
                raise ValueError("missing or extra cell")
            value = float(row[1])
            if not math.isfinite(value):
                raise ValueError("nonfinite value")
            groups.setdefault(row[0], []).append(value)
    if not groups:
        raise ValueError("no data rows")
    result = []
    for group, values in sorted(groups.items()):
        mean = math.fsum(v / len(values) for v in values)
        if not math.isfinite(mean):
            raise ValueError("nonfinite mean")
        result.append(dict(group=group, count=len(values), mean=mean,
                           min=min(values), max=max(values)))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    temporary, published = [], []
    committed = False
    code = 1
    stage = 'output_preparation'
    try:
        if not args.output_dir.is_dir() or any(args.output_dir.iterdir()):
            raise OSError("output directory must exist and be empty")
        stage = 'input'
        rows = summaries(args.input)
        buffer = io.StringIO(newline="")
        writer = csv.DictWriter(buffer, fieldnames=["group", "count", "mean", "min", "max"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        outputs = {"summary.json": json.dumps({"groups": rows}, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n",
                   "summary.csv": buffer.getvalue()}
        outputs["_SUCCESS.json"] = json.dumps({"schema_version": 1, "sha256": {
            name: hashlib.sha256(content.encode("utf-8")).hexdigest()
            for name, content in outputs.items()
        }}, sort_keys=True, separators=(",", ":")) + "\n"
        stage = 'output_publication'
        for name, content in outputs.items():
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=args.output_dir, prefix=".pending-", delete=False) as handle:
                temporary.append(Path(handle.name))
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
        for pending, name in zip(temporary, outputs):
            target = args.output_dir / name
            os.link(pending, target)  # Never overwrite an existing result.
            published.append(target)
        committed = True
        code = 0
    except (ValueError, csv.Error, UnicodeError, OverflowError) as exc:
        print(str(exc), file=sys.stderr)
        code = 2
    except OSError as exc:
        print(str(exc), file=sys.stderr)
        code = 1
        if isinstance(exc, PermissionError) and stage in ('output_preparation', 'output_publication'):
            print('RESEARCHDOCK_FAILURE:OUTPUT_PERMISSION_DENIED', file=sys.stderr)
            code = 75
    finally:
        # Never remove preexisting files. Remove our marker first on rollback.
        cleanup = temporary if committed else list(reversed(published)) + temporary
        for path in cleanup:
            try:
                path.unlink(missing_ok=True)
            except OSError as exc:
                print(f"cleanup failed: {exc}", file=sys.stderr)
                code = 1
        if code != 0 and committed:
            # A cleanup failure invalidates completion even if summaries exist.
            try:
                (args.output_dir / "_SUCCESS.json").unlink(missing_ok=True)
            except OSError as exc:
                print(f"completion invalidation failed: {exc}", file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
