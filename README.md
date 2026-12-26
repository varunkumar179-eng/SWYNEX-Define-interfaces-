# SWYNEX-Define-interfaces

**Simulated Sensor Monitor — Virtual Sensor Interface Definition**  
*SWYNEX Embedded Systems Internship · Curriculum V2 / Task 01*

This repository defines the canonical virtual sensor interface, engineering units, operating bounds, validation error codes, and runnable verification harness for the simulated Sensor Monitor project. All inputs are supplied or clearly labeled synthetic practice data.

## Repository Structure

```text
SWYNEX-Define-interfaces/
├── data/
│   ├── original/
│   │   ├── practice-data.csv         # Supplied 24-record practice input (unmodified)
│   │   ├── data-dictionary.csv       # Supplied field dictionary (unmodified)
│   │   ├── mock-input.json           # Supplied 24-record JSON mirror (unmodified)
│   │   └── validation-template.csv   # Supplied blank validation template (unmodified)
│   └── synthetic_test_cases.json     # Clearly labeled synthetic negative/edge test cases
├── docs/
│   └── interface_spec.md             # Full interface specification, assumptions & limitations
├── include/
│   └── sensor_interface.h            # Embedded C header contract (types, units, error codes)
├── src/
│   └── validate_interface.py         # Zero-dependency Python 3 validator & evaluator
├── validation/
│   ├── processed_output.json         # Generated output with unit annotations & alert states
│   ├── validation-results.csv        # Completed template (test_id, test_case, expected, observed, pass_fail, evidence)
│   └── validation_log.txt            # Full console execution log
└── README.md
```

## Original-to-Output Workflow

```mermaid
flowchart LR
    A["data/original/practice-data.csv<br/>(24 supplied records)"] --> C["src/validate_interface.py"]
    M["data/original/mock-input.json<br/>(parity check)"] --> C
    B["data/synthetic_test_cases.json<br/>(5 labeled invalid cases)"] --> C
    D["include/sensor_interface.h<br/>(C contract & bounds)"] -.mirrors.-> C
    C --> E["validation/processed_output.json"]
    C --> F["validation/validation-results.csv"]
    C --> G["validation/validation_log.txt"]
```

## Interface Summary

| Sensor | Unit | Allowed Range | Observed Count | Observed Range | Threshold Breaches |
| :--- | :--- | :--- | :---: | :---: | :---: |
| `voltage` | `V` | `[0.0, 100.0] V` | 8 | `[19, 87] V` | 4 |
| `current` | `A` | `[0.0, 100.0] A` | 7 | `[9, 72] A` | 3 |
| `temperature` | `degC` | `[-40.0, 125.0] degC` | 9 | `[6, 92] degC` | 6 |

See [`docs/interface_spec.md`](docs/interface_spec.md) for the complete field schema, error code table, assumptions, design decisions, and limitations.

## How to Reproduce

### Requirements
- Python 3.9+ (standard library only; zero external packages required)
- Optional: `gcc` to syntax-check the Embedded C header

### Run Validation & C Header Check

```bash
python3 src/validate_interface.py
gcc -fsyntax-only -Wall -Wextra -Werror include/sensor_interface.h
```

## Validation Summary (`validation/validation-results.csv`)

Follows `validation-template.csv` columns verbatim (`test_id, test_case, expected, observed, pass_fail, evidence`):

| Test ID | Test Case | Expected Result | Pass / Fail |
| :--- | :--- | :--- | :---: |
| `T01` | Normal input | All 24 records in `practice-data.csv` pass (11 normal, 13 breach) and match `mock-input.json` | PASS |
| `T02` | Missing or empty input | Reject `SYNTH-0001` (`value=null`) with `ERR_MISSING_FIELD` without defaulting to `0` | PASS |
| `T03` | Constraint violation | Reject `SYNTH-0002` (`current=-5 A`) with `ERR_VALUE_OUT_OF_RANGE` | PASS |
| `T04` | Empty record object (extra) | Reject `{}` listing all 6 missing required fields | PASS |
| `T05` | Unknown sensor & invalid status (extra) | Reject `sensor='pressure'` and `status='archived'` | PASS |
| `T06` | Invalid timestamp format (extra) | Reject non-ISO-8601 UTC timestamp `01-02-2026 11:00` | PASS |
| `T07` | Threshold breach check (extra) | `SAMPLE-0003` (`temperature`: 71 degC > 56 degC) flagged `breach`, margin `+15.0` | PASS |

`gcc -fsyntax-only -Wall -Wextra -Werror include/sensor_interface.h` exited with code `0` (**PASS**).

## Working Conditions Compliance

- Synthetic/supplied practice data only (`data/original/` + labeled `data/synthetic_test_cases.json`).
- No passwords, API keys, personal records, or real production systems referenced.
