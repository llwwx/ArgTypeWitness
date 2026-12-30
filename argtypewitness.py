"""Find value or type loss during JSON tool-argument round trips."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "ArgTypeWitness"
TAGLINE = "Find value or type loss during JSON tool-argument round trips."


def _validate_json(value, depth=0):
    """Validate even unmatched subtrees, which the diff only records at the root."""
    if depth > 80:
        raise ValueError("depth limit")
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError("argument keys must be strings")
            _validate_json(item, depth + 1)
    elif isinstance(value, list):
        for item in value:
            _validate_json(item, depth + 1)
    elif isinstance(value, float):
        num(value)
    elif value is not None and not isinstance(value, (str, int, bool)):
        raise ValueError("not JSON")


def _arguments(record):
    sides = record.get("json_text", [])
    if (
        not isinstance(sides, list)
        or any(x not in ("before", "after") for x in sides)
        or len(set(sides)) != len(sides)
    ):
        raise ValueError("json_text must list unique before/after sides")
    for side in ("before", "after"):
        value = record[side]
        if side in sides:
            if not isinstance(value, str):
                raise ValueError(f"{side} must be JSON text")
            try:
                value = json.loads(value, object_pairs_hook=_object, parse_constant=_constant)
            except (ValueError, RecursionError) as exc:
                raise ValueError(f"invalid JSON text in {side}: {exc}") from exc
        _validate_json(value)
        yield value


def analyze(data, base_dir):
    def typ(x):
        return {
            type(None): "null",
            bool: "boolean",
            int: "integer",
            float: "float",
            str: "string",
            list: "array",
            dict: "object",
        }.get(type(x), "invalid")

    def digest(x):
        return hashlib.sha256(
            json.dumps(
                x, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
            ).encode()
        ).hexdigest()

    def ptr(p, x):
        return p + "/" + str(x).replace("~", "~0").replace("/", "~1")

    def compare(a, b, p, out, depth):
        if depth > 80:
            raise ValueError("depth limit")
        ta, tb = typ(a), typ(b)
        if "invalid" in (ta, tb):
            raise ValueError("not JSON")
        if ta != tb:
            out.append({"path": p, "reason": "type", "before_type": ta, "after_type": tb})
            return
        if ta == "object":
            for k in sorted(a.keys() - b.keys()):
                out.append({"path": ptr(p, k), "reason": "missing", "before_type": typ(a[k])})
            for k in sorted(b.keys() - a.keys()):
                out.append({"path": ptr(p, k), "reason": "added", "after_type": typ(b[k])})
            for k in sorted(a.keys() & b.keys()):
                compare(a[k], b[k], ptr(p, k), out, depth + 1)
        elif ta == "array":
            for i, (x, y) in enumerate(zip(a, b, strict=False)):
                compare(x, y, ptr(p, i), out, depth + 1)
            for i in range(len(b), len(a)):
                out.append({"path": ptr(p, i), "reason": "missing", "before_type": typ(a[i])})
            for i in range(len(a), len(b)):
                out.append({"path": ptr(p, i), "reason": "added", "after_type": typ(b[i])})
        elif digest(a) != digest(b):
            out.append({"path": p, "reason": "value", "before_type": ta, "after_type": tb})

    seen = set()
    out = []
    bad = 0
    for r in rows(data, "roundtrips"):
        k = r["id"]
        if not isinstance(k, str) or not k or k in seen:
            raise ValueError("invalid call ID")
        seen.add(k)
        diff = []
        before, after = _arguments(r)
        compare(before, after, "", diff, 0)
        bad += len(diff)
        out.append(
            {
                "id": k,
                "before_digest": digest(before),
                "after_digest": digest(after),
                "changes": diff,
            }
        )
    if not out:
        raise ValueError("need round trips")
    return report(not bad, {"roundtrips": len(out), "changed_paths": bad}, {"roundtrips": out})


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
