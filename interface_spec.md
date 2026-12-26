# Virtual Sensor Interface Specification

**Project:** Simulated Sensor Monitor  
**Program:** SWYNEX Embedded Systems Internship — Curriculum V2 / Task 01 (`Define interfaces`)  
**Header Contract:** [`include/sensor_interface.h`](../include/sensor_interface.h)  
**Validator:** [`src/validate_interface.py`](../src/validate_interface.py)

> **Data Notice:** All supplied inputs (`data/original/practice-data.csv`, `data/original/mock-input.json`, `data/original/data-dictionary.csv`) and negative test payloads (`data/synthetic_test_cases.json`) are fictional/synthetic practice data. No real hardware, credentials, or personal records are used.

## 1. Input Schema & Field Contract

Aligned directly with `data/original/data-dictionary.csv`. Every virtual sensor sample MUST provide all 6 required fields. Missing, `null`, or empty values are rejected with `ERR_MISSING_FIELD` and are **never** silently replaced with defaults such as `0`.

| Field | Supplied Meaning (`data-dictionary.csv`) | Type (CSV/JSON / C) | Unit | Allowed Format / Values |
| :--- | :--- | :--- | :--- | :--- |
| `sample_id` | Synthetic identifier; preserve as text | string / `char[16]` | — | `^[A-Z]+-\d{4}$` (e.g., `SAMPLE-0001`) |
| `timestamp` | ISO date/time | string / `char[21]` | UTC | ISO-8601 UTC: `YYYY-MM-DDTHH:MM:SSZ` |
| `sensor` | Sensor; fictional practice value | string / `sensor_type_t` | — | Enum: `voltage`, `current`, `temperature` |
| `value` | Value; fictional practice value | number / `float` | See §2 | Numeric (non-boolean), within sensor range |
| `threshold` | Threshold; fictional practice value | number / `float` | See §2 | Numeric (non-boolean), within sensor range |
| `status` | Status; fictional practice value | string / `sample_status_t` | — | Enum: `open`, `pending`, `closed` |

## 2. Sensor Channels, Units & Operating Bounds

| Sensor (`sensor`) | C Enum | Unit | Symbol | Documented Range | Observed Range (`practice-data.csv`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `voltage` | `SENSOR_TYPE_VOLTAGE` | Volts | `V` | `[0.0, 100.0] V` | `[19, 87] V` (n = 8, 4 breaches) |
| `current` | `SENSOR_TYPE_CURRENT` | Amperes | `A` | `[0.0, 100.0] A` | `[9, 72] A` (n = 7, 3 breaches) |
| `temperature` | `SENSOR_TYPE_TEMPERATURE` | Degrees Celsius | `degC` | `[-40.0, 125.0] degC` | `[6, 92] degC` (n = 9, 6 breaches) |

## 3. Threshold Evaluation Interface

For every validated sample (`is_valid == true`):

- `margin = round(value - threshold, 3)` (in the sensor's canonical unit)
- `alert_state = "breach"` if `value > threshold`, else `"normal"`
- Invalid records return `alert_state = null` and `margin = null` alongside explicit error codes.

## 4. Error Codes

| Error Code | Python Validator | C Header (`sensor_error_t`) | Trigger |
| :--- | :--- | :--- | :--- |
| Missing/empty field | `ERR_MISSING_FIELD` | `SENSOR_ERR_MISSING_FIELD` | Any of the 6 fields absent, `null`, or `""` |
| Invalid ID format | `ERR_INVALID_SAMPLE_ID` | `SENSOR_ERR_INVALID_SAMPLE_ID` | `sample_id` fails `^[A-Z]+-\d{4}$` |
| Invalid timestamp | `ERR_INVALID_TIMESTAMP` | `SENSOR_ERR_INVALID_TIMESTAMP` | Not valid ISO-8601 UTC (`YYYY-MM-DDTHH:MM:SSZ`) |
| Unsupported sensor | `ERR_UNKNOWN_SENSOR` | `SENSOR_ERR_UNKNOWN_SENSOR` | `sensor` not in `{voltage, current, temperature}` |
| Non-numeric value | `ERR_NON_NUMERIC_VALUE` | `SENSOR_ERR_NON_NUMERIC_VALUE` | `value` or `threshold` is string/bool/object |
| Value out of range | `ERR_VALUE_OUT_OF_RANGE` | `SENSOR_ERR_VALUE_OUT_OF_RANGE` | `value` outside channel bounds |
| Threshold out of range | `ERR_THRESHOLD_OUT_OF_RANGE` | `SENSOR_ERR_THRESHOLD_OUT_OF_RANGE` | `threshold` outside channel bounds |
| Invalid status | `ERR_INVALID_STATUS` | `SENSOR_ERR_INVALID_STATUS` | `status` not in `{open, pending, closed}` |

## 5. Assumptions & Design Decisions

1. **Units assigned explicitly:** `data-dictionary.csv` marks `value` and `threshold` as fictional practice values without fixed physical units. Because readings span `6–92`, canonical SI/engineering units (`V`, `A`, `degC`) were standardized across both the C header and Python validator.
2. **Preserve `sample_id` as text:** Explicitly preserved as a string in `load_practice_csv()` and `char[16]` in C to honor `data-dictionary.csv` (`Synthetic identifier; preserve as text`).
3. **Strict presence flags (no silent imputation):** Missing/blank/null fields are never defaulted to `0`. Both `sensor_sample_t` (`has_value`, `has_threshold`) and `validate_record()` fail explicitly with `ERR_MISSING_FIELD`.
4. **UTC timestamps:** All timestamps are locked to ISO-8601 UTC (`Z`) to avoid local timezone ambiguity.
5. **Original-input preservation:** `data/original/` keeps the supplied `practice-data.csv`, `data-dictionary.csv`, `mock-input.json`, and blank `validation-template.csv` unmodified. Completed test evidence is written separately to `validation/validation-results.csv`.

## 6. Limitations

- **No physical ADC/I2C/SPI drivers yet:** Task 01 defines the software interface contract only; register maps, quantization noise, sampling jitter, and calibration curves belong to later firmware tasks.
- **Static simulated bounds:** `[0, 100] V`, `[0, 100] A`, and `[-40, 125] degC` are general simulated ranges rather than datasheet limits for a specific sensor IC (e.g., INA219 or DS18B20).
- **Single-record stateless validation:** Hysteresis, spike filtering, and rate-of-change checks are deferred to Task 02 (`Simulate firmware`) and Task 03 (`Test sensor logic`).
