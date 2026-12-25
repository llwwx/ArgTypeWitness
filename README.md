# ArgTypeWitness

**Find value or type loss during JSON tool-argument round trips.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Compare before/after values recursively at JSON Pointer paths. Distinguish booleans, integers, floats and strings (including 1 vs true), array order, absent versus null, and report types and canonical digests without argument bodies.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
argtypewitness examples/clean.json
argtypewitness examples/flagged.json --json
```

Or run without installing: `python argtypewitness.py examples/clean.json`.

## Input contract

roundtrips [{id,before,after}] each valid JSON values. Exact lexical numeric representation is not preserved beyond Python's JSON number decoding. Maximum compare depth 80. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from argtypewitness import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
roundtrips: 1
changed_paths: 0
exit: 0
```
### Flagged fixture

```text
roundtrips: 1
changed_paths: 3
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Not a cryptographic privacy guarantee: digests of small-domain values can be guessed. Do not use secret arguments. Does not infer acceptable conversions.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.

## Related work

Path escaping follows [RFC 6901](https://www.rfc-editor.org/rfc/rfc6901.html). This tool compares typed round-trip values, not general JSON Patch application.
