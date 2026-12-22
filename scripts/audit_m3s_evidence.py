"""Check the signed local M3S snapshot and its applicability without running workloads."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import uuid

if not __debug__:
    raise SystemExit("Verification requires Python assertions enabled. Disable optimized execution.")

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = Path("runs/m3s-evidence-audit-20261203T170805-5d7f35ca")
# Recorded in docs/M3S_EXIT_REVIEW.md at formal signoff on 2026-12-08.
FREEZE_SHA256 = "c1a857f9cd3a8989e2643da283539b2203f5ac86cf88becd6394ba2ad51a8f07"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def frozen_json(root, relative, expected):
    path = root / relative
    require(path.is_file() and not path.is_symlink(), f"missing or unsafe evidence: {relative}")
    raw = path.read_bytes()
    require(digest(raw) == expected, f"archived digest mismatch: {relative}")
    return json.loads(raw)


def validate_run(path, record, baseline):
    """Validate the fixed original gate set and command evidence, never an empty subset."""
    name = baseline["run"]
    require(record["run_id"] == name and record["status"] == "PASSED", f"{name}: wrong run or status")
    require(record["source_changed_during_run"] == [], f"{name}: in-run source drift")
    checks = record["checks"]
    require(isinstance(checks, list) and len(checks) == baseline["counts"]["PASSED"] > 0,
            f"{name}: incomplete gates")
    require(all(c["name"] and c["status"] == "PASSED" for c in checks)
            and len({c["name"] for c in checks}) == len(checks), f"{name}: invalid gates")
    commands = record["commands"]
    require(isinstance(commands, list) and len(commands) == baseline["command_count"] > 0,
            f"{name}: incomplete commands")
    for index, command in enumerate(commands, 1):
        require(isinstance(command["argv"], list) and command["argv"]
                and type(command["exit_code"]) is int and command["exit_code"] == 0,
                f"{name}: invalid command {index}")
        for channel in ("stdout", "stderr"):
            expected = f"{index:04d}.{channel}.txt"
            output = path / expected
            require(command[channel] == expected and output.is_file() and not output.is_symlink(),
                    f"{name}: missing or unsafe {expected}")
    sources = record["source_sha256"]
    require(isinstance(sources, dict) and sources, f"{name}: missing source manifest")
    for rel, value in sources.items():
        require(not Path(rel).is_absolute() and ".." not in Path(rel).parts and re.fullmatch("[0-9a-f]{64}", value),
                f"{name}: invalid source manifest")


def audit(root, result):
    freeze = frozen_json(root, ARCHIVE / "exit-source-evidence-freeze.json", FREEZE_SHA256)
    prior = ARCHIVE / "audit.json"
    report = frozen_json(root, prior, freeze["evidence"][str(prior)])
    runs = report["runs"]
    require(report["exit_code"] == 0 and len(runs) == len({run["run"] for run in runs}) == 13,
            "invalid frozen audit inventory")
    expected_sources = {}
    for baseline in runs:
        name = baseline["run"]
        relative = Path("runs") / name / "results.json"
        expected = freeze["evidence"][str(relative)]
        require(expected == baseline["results_sha256"], f"{name}: inconsistent frozen result")
        record = frozen_json(root, relative, expected)
        validate_run((root / relative).parent, record, baseline)
        # The frozen audit records exact reviewed DTO and uninvoked helper deltas.
        # No new source version can inherit those exceptions by filename.
        sources = dict(record["source_sha256"])
        for change in baseline["changed"]:
            rel = change["path"]
            require(sources[rel] == change["archived_sha256"], f"{name}: inconsistent historical delta")
            sources[rel] = change["current_sha256"]
        for rel, value in sources.items():
            require(expected_sources.setdefault(rel, value) == value, f"{name}: conflicting source versions")
        result["runs"].append(baseline)
    result["historical_evidence"] = "VERIFIED"
    for rel, value in sorted(expected_sources.items()):
        path = root / rel
        current = digest(path.read_bytes()) if path.is_file() and not path.is_symlink() else None
        result["source_sha256"][rel] = current
        if value != current:
            result["source_drift"].append(dict(path=rel, frozen_sha256=value, current_sha256=current))
    result["applicability"] = "NOT_APPLICABLE" if result["source_drift"] else "MATCHED"
    require(not result["source_drift"], "archived runs do not certify changed or missing sources")


def main():
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    folder = ROOT / "runs" / ("m3s-evidence-audit-" + stamp + "-" + uuid.uuid4().hex[:8])
    folder.mkdir(parents=True)
    result = dict(kind="Executed static-only historical evidence audit",
                  command=".local/api-venv/bin/python scripts/audit_m3s_evidence.py",
                  scope="13 frozen results, command output presence, source applicability. No runtime rerun.",
                  historical_evidence="UNVERIFIED", applicability="UNVERIFIED",
                  runs=[], failure=None, source_sha256={}, source_drift=[])
    try:
        audit(ROOT, result)
    except Exception as exc:
        result["failure"] = f"{type(exc).__name__}: {exc}".replace(str(ROOT), "<REPO>")
    result["exit_code"] = int(result["failure"] is not None)
    (folder / "audit.json").write_text(json.dumps(result, indent=2) + "\n")
    summary = f"Historical evidence: {result['historical_evidence']}. Applicability: {result['applicability']}."
    (folder / "stdout.txt").write_text(summary + "\n")
    (folder / "stderr.txt").write_text((result["failure"] or "") + "\n")
    print(summary, str(folder.relative_to(ROOT)) + "/audit.json")
    return result["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
