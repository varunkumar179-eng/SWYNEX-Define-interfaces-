#!/usr/bin/env python3
"""
Virtual Sensor Interface Validator & Demonstration Runner
SWYNEX Embedded Systems Internship - Curriculum V2 / Task 01

Primary input: data/original/practice-data.csv (24 records, 6 fields)
Parity check:  data/original/mock-input.json
Negative tests: data/synthetic_test_cases.json (clearly labeled synthetic)
Output table:  validation/validation-results.csv (matches validation-template.csv schema)

Usage:
    python3 src/validate_interface.py
"""

from __future__ import annotations

import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Canonical sensor interface specification (mirrors include/sensor_interface.h)
REQUIRED_FIELDS = ("sample_id", "timestamp", "sensor", "value", "threshold", "status")

SENSOR_SPECS: dict[str, dict[str, Any]] = {
    "voltage": {"unit": "V", "min": 0.0, "max": 100.0},
    "current": {"unit": "A", "min": 0.0, "max": 100.0},
    "temperature": {"unit": "degC", "min": -40.0, "max": 125.0},
}

VALID_STATUSES = {"open", "pending", "closed"}
SAMPLE_ID_PATTERN = re.compile(r"^[A-Z]+-\d{4}$")
TIMESTAMP_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def load_practice_csv(csv_path: Path) -> list[dict[str, Any]]:
    """Load practice-data.csv, preserving sample_id as text and never imputing blanks."""
    records: list[dict[str, Any]] = []
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            parsed: dict[str, Any] = {
                "sample_id": row["sample_id"] if row.get("sample_id") != "" else None,
                "timestamp": row["timestamp"] if row.get("timestamp") != "" else None,
                "sensor": row["sensor"] if row.get("sensor") != "" else None,
                "status": row["status"] if row.get("status") != "" else None,
            }
            for num_field in ("value", "threshold"):
                raw = row.get(num_field, "")
                if raw is None or raw == "":
                    parsed[num_field] = None
                else:
                    try:
                        val = float(raw)
                        parsed[num_field] = int(val) if val.is_integer() else val
                    except ValueError:
                        parsed[num_field] = raw  # Preserve invalid string so validator catches it
            records.append(parsed)
    return records


def validate_record(record: Any) -> dict[str, Any]:
    """Validate a single sensor sample record against the interface contract."""
    errors: list[str] = []

    if not isinstance(record, dict):
        return {
            "sample_id": None,
            "is_valid": False,
            "errors": ["ERR_NOT_AN_OBJECT: Record must be a JSON object"],
            "unit": None,
            "alert_state": None,
            "margin": None,
        }

    # Check presence of all required fields (never silently replace missing/null)
    missing = [f for f in REQUIRED_FIELDS if f not in record or record[f] is None or record[f] == ""]
    if missing:
        errors.append(f"ERR_MISSING_FIELD: Missing or empty required field(s): {', '.join(missing)}")

    # sample_id (preserve as text)
    sample_id = record.get("sample_id")
    if sample_id is not None and sample_id != "":
        if not isinstance(sample_id, str) or not SAMPLE_ID_PATTERN.match(sample_id):
            errors.append(f"ERR_INVALID_SAMPLE_ID: '{sample_id}' does not match ^[A-Z]+-\\d{{4}}$")

    # timestamp (ISO-8601 UTC)
    timestamp = record.get("timestamp")
    if timestamp is not None and timestamp != "":
        if not isinstance(timestamp, str) or not TIMESTAMP_PATTERN.match(timestamp):
            errors.append(
                f"ERR_INVALID_TIMESTAMP: '{timestamp}' is not ISO-8601 UTC (YYYY-MM-DDTHH:MM:SSZ)"
            )
        else:
            try:
                datetime.strptime(timestamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            except ValueError:
                errors.append(f"ERR_INVALID_TIMESTAMP: '{timestamp}' is not a valid calendar date/time")

    # sensor & canonical engineering unit lookup
    sensor = record.get("sensor")
    unit = None
    spec = None
    if sensor is not None and sensor != "":
        if not isinstance(sensor, str) or sensor not in SENSOR_SPECS:
            errors.append(
                f"ERR_UNKNOWN_SENSOR: '{sensor}' not in {sorted(SENSOR_SPECS.keys())}"
            )
        else:
            spec = SENSOR_SPECS[sensor]
            unit = spec["unit"]

    # value
    value = record.get("value")
    numeric_value = None
    if value is not None and value != "":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            errors.append(f"ERR_NON_NUMERIC_VALUE: value='{value}' must be numeric")
        else:
            numeric_value = float(value)
            if spec and not (spec["min"] <= numeric_value <= spec["max"]):
                errors.append(
                    f"ERR_VALUE_OUT_OF_RANGE: {numeric_value} {unit} outside "
                    f"[{spec['min']}, {spec['max']}] {unit}"
                )

    # threshold
    threshold = record.get("threshold")
    numeric_threshold = None
    if threshold is not None and threshold != "":
        if isinstance(threshold, bool) or not isinstance(threshold, (int, float)):
            errors.append(f"ERR_NON_NUMERIC_VALUE: threshold='{threshold}' must be numeric")
        else:
            numeric_threshold = float(threshold)
            if spec and not (spec["min"] <= numeric_threshold <= spec["max"]):
                errors.append(
                    f"ERR_THRESHOLD_OUT_OF_RANGE: {numeric_threshold} {unit} outside "
                    f"[{spec['min']}, {spec['max']}] {unit}"
                )

    # status
    status = record.get("status")
    if status is not None and status != "":
        if not isinstance(status, str) or status not in VALID_STATUSES:
            errors.append(f"ERR_INVALID_STATUS: '{status}' not in {sorted(VALID_STATUSES)}")

    is_valid = len(errors) == 0
    alert_state = None
    margin = None
    if is_valid and numeric_value is not None and numeric_threshold is not None:
        margin = round(numeric_value - numeric_threshold, 3)
        alert_state = "breach" if numeric_value > numeric_threshold else "normal"

    return {
        "sample_id": sample_id,
        "timestamp": timestamp,
        "sensor": sensor,
        "value": value,
        "unit": unit,
        "threshold": threshold,
        "status": status,
        "is_valid": is_valid,
        "alert_state": alert_state,
        "margin": margin,
        "errors": errors,
    }


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    practice_csv_path = repo_root / "data" / "original" / "practice-data.csv"
    mock_json_path = repo_root / "data" / "original" / "mock-input.json"
    synthetic_path = repo_root / "data" / "synthetic_test_cases.json"
    out_dir = repo_root / "validation"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Load primary supplied input (practice-data.csv) and verify parity with mock-input.json
    practice_records = load_practice_csv(practice_csv_path)
    with mock_json_path.open("r", encoding="utf-8") as f:
        mock_records = json.load(f)
    csv_json_match = practice_records == mock_records

    processed = [validate_record(rec) for rec in practice_records]
    valid_count = sum(1 for r in processed if r["is_valid"])
    breach_count = sum(1 for r in processed if r["alert_state"] == "breach")
    normal_count = sum(1 for r in processed if r["alert_state"] == "normal")

    # Sensor summary stats
    sensor_summary: dict[str, dict[str, Any]] = {}
    for sensor_name, spec in SENSOR_SPECS.items():
        subset = [r for r in processed if r["sensor"] == sensor_name and r["is_valid"]]
        vals = [r["value"] for r in subset]
        sensor_summary[sensor_name] = {
            "unit": spec["unit"],
            "count": len(subset),
            "min_value": min(vals) if vals else None,
            "max_value": max(vals) if vals else None,
            "breaches": sum(1 for r in subset if r["alert_state"] == "breach"),
        }

    # Save processed output JSON
    processed_output_path = out_dir / "processed_output.json"
    with processed_output_path.open("w", encoding="utf-8") as f:
        json.dump(
            {
                "primary_source": "data/original/practice-data.csv",
                "parity_check_mock_json_exact_match": csv_json_match,
                "total_records": len(processed),
                "valid_records": valid_count,
                "invalid_records": len(processed) - valid_count,
                "alert_summary": {"normal": normal_count, "breach": breach_count},
                "sensor_summary": sensor_summary,
                "records": processed,
            },
            f,
            indent=2,
        )

    # 2. Populate validation-results.csv matching validation-template.csv columns verbatim
    # Header: test_id,test_case,expected,observed,pass_fail,evidence
    with synthetic_path.open("r", encoding="utf-8") as f:
        synthetic_cases = {c["test_id"]: c for c in json.load(f)["cases"]}

    def run_synthetic(synth_id: str) -> dict[str, Any]:
        return validate_record(synthetic_cases[synth_id]["payload"])

    t01_pass = valid_count == 24 and csv_json_match
    t02_res = run_synthetic("TC-02")  # Missing/null 'value'
    t02_pass = (not t02_res["is_valid"]) and any("ERR_MISSING_FIELD" in e for e in t02_res["errors"])

    t03_res = run_synthetic("TC-04")  # Negative current (-5 A)
    t03_pass = (not t03_res["is_valid"]) and any("ERR_VALUE_OUT_OF_RANGE" in e for e in t03_res["errors"])

    t04_res = run_synthetic("TC-03")  # Empty object {}
    t04_pass = (not t04_res["is_valid"]) and any("ERR_MISSING_FIELD" in e for e in t04_res["errors"])

    t05_res = run_synthetic("TC-05")  # Unknown sensor + invalid status
    t05_pass = (
        (not t05_res["is_valid"])
        and any("ERR_UNKNOWN_SENSOR" in e for e in t05_res["errors"])
        and any("ERR_INVALID_STATUS" in e for e in t05_res["errors"])
    )

    t06_res = run_synthetic("TC-06")  # Invalid timestamp format
    t06_pass = (not t06_res["is_valid"]) and any("ERR_INVALID_TIMESTAMP" in e for e in t06_res["errors"])

    sample_0003 = next((r for r in processed if r["sample_id"] == "SAMPLE-0003"), None)
    t07_pass = bool(
        sample_0003
        and sample_0003["is_valid"]
        and sample_0003["alert_state"] == "breach"
        and sample_0003["margin"] == 15.0
    )

    validation_rows = [
        {
            "test_id": "T01",
            "test_case": "Normal input",
            "expected": (
                "All 24 records in practice-data.csv pass schema, unit, and range checks with 0 errors "
                "and match mock-input.json exactly."
            ),
            "observed": (
                f"{valid_count}/24 valid, {len(processed) - valid_count} invalid; "
                f"normal={normal_count}, breach={breach_count}; mock-input parity={csv_json_match}."
            ),
            "pass_fail": "PASS" if t01_pass else "FAIL",
            "evidence": "validation/processed_output.json & validation/validation_log.txt",
        },
        {
            "test_id": "T02",
            "test_case": "Missing or empty input",
            "expected": (
                "Reject SYNTH-0001 (value=null) with ERR_MISSING_FIELD; never silently substitute 0."
            ),
            "observed": f"is_valid={t02_res['is_valid']}; {' | '.join(t02_res['errors'])}",
            "pass_fail": "PASS" if t02_pass else "FAIL",
            "evidence": "data/synthetic_test_cases.json (TC-02) & validation/validation_log.txt",
        },
        {
            "test_id": "T03",
            "test_case": "Constraint violation",
            "expected": (
                "Reject SYNTH-0002 (current=-5 A) with ERR_VALUE_OUT_OF_RANGE for violating [0.0, 100.0] A."
            ),
            "observed": f"is_valid={t03_res['is_valid']}; {' | '.join(t03_res['errors'])}",
            "pass_fail": "PASS" if t03_pass else "FAIL",
            "evidence": "data/synthetic_test_cases.json (TC-04) & validation/validation_log.txt",
        },
        {
            "test_id": "T04",
            "test_case": "Empty record object (extra)",
            "expected": "Reject {} and report all 6 missing required fields.",
            "observed": f"is_valid={t04_res['is_valid']}; {' | '.join(t04_res['errors'])}",
            "pass_fail": "PASS" if t04_pass else "FAIL",
            "evidence": "data/synthetic_test_cases.json (TC-03) & validation/validation_log.txt",
        },
        {
            "test_id": "T05",
            "test_case": "Unknown sensor and invalid status (extra)",
            "expected": "Reject sensor='pressure' and status='archived' with both error codes.",
            "observed": f"is_valid={t05_res['is_valid']}; {' | '.join(t05_res['errors'])}",
            "pass_fail": "PASS" if t05_pass else "FAIL",
            "evidence": "data/synthetic_test_cases.json (TC-05) & validation/validation_log.txt",
        },
        {
            "test_id": "T06",
            "test_case": "Invalid timestamp format (extra)",
            "expected": "Reject non-ISO-8601 UTC timestamp '01-02-2026 11:00'.",
            "observed": f"is_valid={t06_res['is_valid']}; {' | '.join(t06_res['errors'])}",
            "pass_fail": "PASS" if t06_pass else "FAIL",
            "evidence": "data/synthetic_test_cases.json (TC-06) & validation/validation_log.txt",
        },
        {
            "test_id": "T07",
            "test_case": "Threshold breach check (extra)",
            "expected": "SAMPLE-0003 (temperature 71 degC > 56 degC) flagged breach, margin=+15.0.",
            "observed": (
                f"is_valid={sample_0003['is_valid']}, alert_state='{sample_0003['alert_state']}', "
                f"unit='{sample_0003['unit']}', margin={sample_0003['margin']}."
                if sample_0003
                else "Record not found."
            ),
            "pass_fail": "PASS" if t07_pass else "FAIL",
            "evidence": "validation/processed_output.json (SAMPLE-0003)",
        },
    ]

    # Remove superseded filename if present
    old_csv = out_dir / "validation_results.csv"
    if old_csv.exists():
        old_csv.unlink()

    results_csv_path = out_dir / "validation-results.csv"
    with results_csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"],
        )
        writer.writeheader()
        writer.writerows(validation_rows)

    # Print and save human-readable execution log
    lines = [
        "=== SWYNEX Sensor Monitor Interface Validation Log ===",
        f"Primary input: data/original/practice-data.csv ({len(practice_records)} records)",
        f"Parity check vs data/original/mock-input.json: {'EXACT MATCH' if csv_json_match else 'MISMATCH'}",
        f"Valid records: {valid_count}/{len(practice_records)} | Normal: {normal_count} | Breach: {breach_count}",
        "",
        "--- Sensor Summary ---",
    ]
    for name, s in sensor_summary.items():
        lines.append(
            f"  {name:11s} | unit={s['unit']:4s} | count={s['count']:2d} | "
            f"range=[{s['min_value']}, {s['max_value']}] | breaches={s['breaches']}"
        )
    lines.append("")
    lines.append("--- Validation Cases (validation-template.csv format) ---")
    passed_cases = 0
    for row in validation_rows:
        if row["pass_fail"] == "PASS":
            passed_cases += 1
        lines.append(f"[{row['pass_fail']}] {row['test_id']} — {row['test_case']}")
        lines.append(f"       Expected: {row['expected']}")
        lines.append(f"       Observed: {row['observed']}")
    lines.append("")
    lines.append(f"TOTAL CASES PASSED: {passed_cases}/{len(validation_rows)}")

    log_text = "\n".join(lines) + "\n"
    (out_dir / "validation_log.txt").write_text(log_text, encoding="utf-8")
    print(log_text)


if __name__ == "__main__":
    main()
