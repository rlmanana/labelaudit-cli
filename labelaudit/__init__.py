"""Audit classification labels stored as JSONL."""

from .audit import (
    AuditResult,
    Record,
    RecordError,
    audit_file,
    audit_records,
    load_records,
    parse_record,
)

__all__ = [
    "AuditResult",
    "Record",
    "RecordError",
    "audit_file",
    "audit_records",
    "load_records",
    "parse_record",
]

__version__ = "0.1.0"
