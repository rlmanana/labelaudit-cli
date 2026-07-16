"""Core audit logic for JSONL classification datasets."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

LABEL_KEY = "label"
KEY_FIELDS = ("text", "id", "prompt")


class RecordError(ValueError):
    """Raised when a JSONL line cannot be read as a labelled record."""


@dataclass(frozen=True)
class Record:
    """One labelled record with the line it came from."""

    line_no: int
    label: str
    key: str


@dataclass
class AuditResult:
    """Aggregated findings for a single JSONL file."""

    total: int = 0
    label_counts: Counter = field(default_factory=Counter)
    rare_labels: dict = field(default_factory=dict)
    conflicts: dict = field(default_factory=dict)
    errors: list = field(default_factory=list)

    @property
    def clean(self) -> bool:
        return not (self.rare_labels or self.conflicts or self.errors)

    @property
    def label_total(self) -> int:
        return len(self.label_counts)


def record_key(obj: dict, line_no: int) -> str:
    """Pick the first usable identity field, falling back to the line number."""
    for name in KEY_FIELDS:
        value = obj.get(name)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return f"line-{line_no}"


def parse_record(line_no: int, text: str) -> Record:
    """Parse one JSONL line into a record or raise RecordError."""
    try:
        obj = json.loads(text)
    except json.JSONDecodeError as exc:
        raise RecordError(f"line {line_no}: invalid json ({exc.msg})") from None
    if not isinstance(obj, dict):
        raise RecordError(f"line {line_no}: record is not an object")
    label = obj.get(LABEL_KEY)
    if not isinstance(label, str) or not label.strip():
        raise RecordError(f"line {line_no}: missing string label")
    return Record(line_no=line_no, label=label.strip(), key=record_key(obj, line_no))


def load_records(path: Path) -> tuple[list[Record], list[str]]:
    """Read a JSONL file, skipping blank lines and collecting parse errors."""
    records: list[Record] = []
    errors: list[str] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, raw in enumerate(handle, start=1):
            text = raw.strip()
            if not text:
                continue
            try:
                records.append(parse_record(line_no, text))
            except RecordError as exc:
                errors.append(str(exc))
    return records, errors


def audit_records(records: list[Record], errors: list[str], min_count: int = 20) -> AuditResult:
    """Count labels and detect rare classes plus conflicting duplicates."""
    result = AuditResult(errors=list(errors))
    labels_by_key: dict[str, set[str]] = {}
    for record in records:
        result.total += 1
        result.label_counts[record.label] += 1
        labels_by_key.setdefault(record.key, set()).add(record.label)
    result.rare_labels = {
        label: count
        for label, count in sorted(result.label_counts.items())
        if count < min_count
    }
    result.conflicts = {
        key: sorted(labels)
        for key, labels in sorted(labels_by_key.items())
        if len(labels) > 1
    }
    return result


def audit_file(path: Path, min_count: int = 20) -> AuditResult:
    """Load and audit a JSONL file in one step."""
    records, errors = load_records(path)
    return audit_records(records, errors, min_count)
