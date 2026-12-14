"""Tests for the label audit pipeline."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from labelaudit.audit import audit_file, audit_records, load_records, parse_record
from labelaudit.cli import main, render_text


def write_jsonl(path: Path, rows: list[dict]) -> Path:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row) + "\n")
    return path


class ParseRecordTest(unittest.TestCase):
    def test_parses_label_and_key(self):
        record = parse_record(1, json.dumps({"text": "hello", "label": "greet"}))
        self.assertEqual(record.label, "greet")
        self.assertEqual(record.key, "hello")

    def test_rejects_missing_label(self):
        with self.assertRaises(ValueError):
            parse_record(2, json.dumps({"text": "hello"}))

    def test_rejects_broken_json(self):
        with self.assertRaises(ValueError):
            parse_record(3, "{not json")


class AuditRecordsTest(unittest.TestCase):
    def test_flags_rare_labels(self):
        records = [
            parse_record(index, json.dumps({"text": f"t{index}", "label": "common"}))
            for index in range(3)
        ]
        records.append(parse_record(4, json.dumps({"text": "rare", "label": "sparse"})))
        result = audit_records(records, [], min_count=2)
        self.assertEqual(result.rare_labels, {"sparse": 1})
        self.assertEqual(result.total, 4)

    def test_detects_conflicting_duplicates(self):
        records = [
            parse_record(1, json.dumps({"text": "same", "label": "a"})),
            parse_record(2, json.dumps({"text": "same", "label": "b"})),
        ]
        result = audit_records(records, [], min_count=1)
        self.assertEqual(result.conflicts, {"same": ["a", "b"]})
        self.assertFalse(result.clean)

    def test_clean_dataset(self):
        records = [parse_record(1, json.dumps({"text": "x", "label": "a"}))]
        self.assertTrue(audit_records(records, [], min_count=1).clean)


class FileTest(unittest.TestCase):
    def test_load_skips_blank_lines_and_collects_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "train.jsonl"
            path.write_text(
                json.dumps({"text": "a", "label": "one"}) + "\n\n{bad\n",
                encoding="utf-8",
            )
            records, errors = load_records(path)
        self.assertEqual(len(records), 1)
        self.assertEqual(len(errors), 1)

    def test_audit_file_counts_labels(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_jsonl(
                Path(tmp) / "train.jsonl",
                [{"text": "a", "label": "one"}, {"text": "b", "label": "one"}],
            )
            result = audit_file(path, min_count=1)
        self.assertEqual(result.label_counts["one"], 2)


class CliTest(unittest.TestCase):
    def test_strict_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_jsonl(Path(tmp) / "train.jsonl", [{"text": "a", "label": "one"}])
            code = main([str(path), "--min-count", "5", "--strict"])
        self.assertEqual(code, 3)

    def test_missing_file(self):
        self.assertEqual(main(["/nonexistent/train.jsonl"]), 2)

    def test_text_report_lists_rare_labels(self):
        records = [parse_record(1, json.dumps({"text": "a", "label": "one"}))]
        result = audit_records(records, [], min_count=5)
        text = render_text(result, 5)
        self.assertIn("rare labels", text)
        self.assertIn("one", text)


if __name__ == "__main__":
    unittest.main()
