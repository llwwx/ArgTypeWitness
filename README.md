<div align="center">

<img src="assets/banner.svg" alt="ArgTypeWitness · The same booking field returns as an integer instead of a boolean" width="100%">

**Detect a tool argument that changed JSON type in transit, even inside a serialized response.**

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/ArgTypeWitness/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

Python treats the JSON boolean `true` as `True`, which compares equal to `1`. A booking API may interpret a switch as a quantity. Check the **type at the exact path**.

## One minute · Compare a tool call with its wire format

The client sent `{"seat":5,"extra/bag":true}`. A trace stores the response as a JSON string with `"extra/bag":1`. Set `"json_text":["after"]` on that call to expose the changed field.

Run from the checkout with Python 3.11+. No install needed.

```bash
python argtypewitness.py examples/wire_arguments.json --json
```

[Input](examples/wire_arguments.json) · [Full report](examples/wire_arguments.report.json) · Exit `1` · `details.roundtrips[0].changes`

```json
[{"path": "/extra~1bag", "reason": "type", "before_type": "boolean", "after_type": "integer"}]
```

List `before`, `after`, or both once per roundtrip. Each selected side must be a string containing strict JSON. It is decoded **once** before hashing and comparing. Unselected strings stay literal. Duplicate keys, non-finite numbers and trees deeper than 80 levels are input errors, including in added or removed branches. Paths escape `/` as `~1` and `~` as `~0`.

<img src="assets/demo.svg" alt="wire_arguments.json · ArgTypeWitness terminal output and exit 1" width="100%">

## Why ArgTypeWitness?

- A boolean becomes an integer.
- A missing key masquerades as null.
- An array changes order during a round trip.

<img src="assets/concept.svg" alt="The same booking field returns as an integer instead of a boolean" width="100%">

Read `/extra~1bag` as one property. The `~1` escape represents the slash in the literal key `extra/bag`. The seat remains unchanged.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python argtypewitness.py examples/clean.json
python -m pip install .
argtypewitness examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
argtypewitness examples/flagged.json
```

## How it works

Compare decoded values recursively, tracking array positions and object keys. The values `true`, `1`, `1.0` and `"1"` have different types. A missing field also differs from `null`. Each record reports changed paths, types and canonical digests without reproducing argument bodies.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from argtypewitness import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["roundtrips"][0]["after"]["qty"] = "1"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "roundtrips": 1,
  "changed_paths": 1
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
argtypewitness examples/clean.json --json > report.json
```

## Input and output

Provide a nonempty `roundtrips` list. Each item needs a unique nonempty string `id` and JSON values `before` and `after`. The depth limit is 80, including unmatched branches. Numeric spelling can be lost during JSON decoding.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `roundtrips` | array (1) | array (1) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `roundtrips` | `1` | `1` |
| `changed_paths` | `0` | `3` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
argtypewitness [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Remove secrets before comparing. Values drawn from small sets can be guessed by comparing digests. The caller decides which conversions are acceptable.

## Related work

Paths use [RFC 6901](https://www.rfc-editor.org/rfc/rfc6901.html) escaping. In a key, `~` becomes `~0` and `/` becomes `~1`. The comparison reports typed differences without applying JSON Patch operations.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
