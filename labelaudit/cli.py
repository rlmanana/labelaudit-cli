"""Command line interface for the label audit."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .audit import AuditResult, audit_file


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="labelaudit",
        description="Audit classification labels in a JSONL file for rare classes and conflicting duplicates.",
    )
    parser.add_argument("path", type=Path, help="JSONL file with one labelled record per line")
    parser.add_argument(
        "--min-count",
        type=int,
        default=20,
        help="labels below this count are reported as rare (default: 20)",
    )
    parser.add_argument("--json", action="store_true", help="emit the report as JSON")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="exit 3 when rare labels or conflicting duplicates are present",
    )
    return parser


def payload(result: AuditResult, min_count: int) -> dict:
    """Build the JSON report body."""
    return {
        "total": result.total,
        "labels": result.label_total,
        "min_count": min_count,
        "rare_labels": result.rare_labels,
        "conflicts": result.conflicts,
        "errors": result.errors,
    }


def render_text(result: AuditResult, min_count: int, limit: int = 10) -> str:
    """Render a compact human readable report."""
    lines = [
        f"records    {result.total}",
        f"labels     {result.label_total}",
        f"min count  {min_count}",
        "",
        f"rare labels ({len(result.rare_labels)}):",
    ]
    rare = list(result.rare_labels.items())[:limit]
    if rare:
        for label, count in rare:
            lines.append(f"  {label}  {count}")
    else:
        lines.append("  none")
    lines.append("")
    lines.append(f"conflicting duplicates ({len(result.conflicts)}):")
    if result.conflicts:
        for key, labels in list(result.conflicts.items())[:limit]:
            lines.append(f"  {key}  ->  {', '.join(labels)}")
    else:
        lines.append("  none")
    if result.errors:
        lines.append("")
        lines.append(f"parse errors ({len(result.errors)}):")
        for error in result.errors[:limit]:
            lines.append(f"  {error}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.min_count < 1:
        parser.error("--min-count must be a positive integer")
    if not args.path.is_file():
        print(f"labelaudit: no such file: {args.path}", file=sys.stderr)
        return 2
    result = audit_file(args.path, args.min_count)
    if args.json:
        print(json.dumps(payload(result, args.min_count), indent=2, sort_keys=True))
    else:
        print(render_text(result, args.min_count))
    if result.errors:
        return 2
    if args.strict and (result.rare_labels or result.conflicts):
        return 3
    return 0
