"""Regressions for wire arguments."""

import json
import unittest
from pathlib import Path

from argtypewitness import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"


def example(name="wire_arguments"):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8"))


class WireArgumentsTests(unittest.TestCase):
    def test_published_report_and_input_stability(self):
        data = example()
        self.assertEqual(analyze(data, ROOT), example("wire_arguments.report"))
        self.assertEqual(data, example())

    def test_types_and_escaping(self):
        changes = analyze(example(), ROOT)["details"]["roundtrips"][0]["changes"]
        self.assertEqual(
            changes,
            [
                {
                    "path": "/extra~1bag",
                    "reason": "type",
                    "before_type": "boolean",
                    "after_type": "integer",
                }
            ],
        )

    def test_decode_exactly_once_and_hash_parsed_value(self):
        record = {"id": "r", "before": "1", "after": json.dumps("1"), "json_text": ["after"]}
        data = {"roundtrips": [record]}
        item = analyze(data, ROOT)["details"]["roundtrips"][0]
        self.assertEqual(item["before_digest"], item["after_digest"])
        record["json_text"] = ["before", "after"]
        self.assertFalse(analyze(data, ROOT)["ok"])
        record["after"] = "1"
        self.assertTrue(analyze(data, ROOT)["ok"])

    def test_strict_transport_errors(self):
        for value in ['{"x":1,"x":2}', "{", "[NaN]", "[1e999]", 1]:
            data = example()
            data["roundtrips"][0]["after"] = value
            with self.assertRaises(ValueError):
                analyze(data, ROOT)
        for sides in (["before"], ["after", "after"], ["first"], "after", None):
            data = example()
            data["roundtrips"][0]["json_text"] = sides
            with self.assertRaises(ValueError):
                analyze(data, ROOT)

    def test_unmatched_branches_are_validated(self):
        for extra in ({3: None}, (1, 2), float("inf")):
            data = example()
            data["roundtrips"][0]["before"]["extra"] = extra
            with self.assertRaises(ValueError):
                analyze(data, ROOT)
        deep = []
        for _ in range(81):
            deep = [deep]
        data = example()
        data["roundtrips"][0]["before"]["extra"] = deep
        with self.assertRaisesRegex(ValueError, "depth"):
            analyze(data, ROOT)
