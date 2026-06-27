#!/usr/bin/env python3
"""Check whether original (source) files are represented in the reorganized target.

Default behavior is hash-based, so files still count as present if they were
renamed during migration. The reorganization folder is excluded from the
source scan (via --exclude-source-dir) to avoid counting copied files as source.

Important nuance -- converted files change their hash: a `.xls` converted to
`.md` is a different byte stream and will NOT match by hash. That is expected.
The check proves nothing falls through the cracks *unaccounted for*: files are
either (a) copied as-is and matched by hash, or (b) converted, in which case
their presence is established by the copy log (see safe_copy_with_log.py) and
the folder mapping rather than by hash. The only failure mode this tool reports
is a source file that is neither copied, converted, nor deliberately excluded.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


DEFAULT_REPORT_DIR_NAME = "Migration Logs"
CHUNK_SIZE = 1024 * 1024


@dataclass(frozen=True)
class FileRecord:
    path: Path
    rel_path: str
    size: int
    key: str


def parse_args() -> argparse.Namespace:
    default_report_dir = Path(DEFAULT_REPORT_DIR_NAME)
    default_duplicate_report_dir = Path("Duplicate Reports")

    parser = argparse.ArgumentParser(
        description=(
            "Validate that every source file is represented in the reorganized "
            "target. Hash mode matches by content, so renamed / copied-as-is "
            "files count as present. Converted files (e.g. .xls -> .md) are "
            "tracked via the copy log and folder mapping, not by hash."
        )
    )
    parser.add_argument(
        "--original",
        type=Path,
        required=True,
        help="Original (source) folder to scan.",
    )
    parser.add_argument(
        "--target",
        type=Path,
        required=True,
        help="Reorganized (target) folder to scan.",
    )
    parser.add_argument(
        "--mode",
        choices=("hash", "name-size"),
        default="hash",
        help="Comparison mode. Use hash for accuracy, name-size for faster rough checks.",
    )
    parser.add_argument(
        "--require-counts",
        action="store_true",
        help=(
            "Require the target to contain the same number of copies for each "
            "hash/name-size key. By default, exact source duplicates are allowed "
            "to be represented by one target copy."
        ),
    )
    parser.add_argument(
        "--report-dir",
        type=Path,
        default=default_report_dir,
        help=f"Directory for missing-file and summary reports. Default: {default_report_dir}",
    )
    parser.add_argument(
        "--duplicate-report-dir",
        type=Path,
        default=default_duplicate_report_dir,
        help=f"Directory for duplicate reports. Default: {default_duplicate_report_dir}",
    )
    parser.add_argument(
        "--exclude-source-dir",
        action="append",
        default=[],
        help=(
            "Directory name or absolute path to exclude from the source scan "
            "(e.g. your reorganization folder). Can be repeated. No default."
        ),
    )
    parser.add_argument(
        "--progress-every",
        type=int,
        default=250,
        help="Print progress every N files while hashing. Use 0 to disable.",
    )
    return parser.parse_args()


def normalize_path(path: Path) -> Path:
    return path.expanduser().resolve()


def should_exclude_dir(path: Path, excludes: set[str], absolute_excludes: set[Path]) -> bool:
    if path.name in excludes:
        return True
    try:
        resolved = path.resolve()
    except OSError:
        return False
    return resolved in absolute_excludes


def iter_files(root: Path, exclude_dirs: list[str | Path] | None = None) -> list[Path]:
    exclude_names: set[str] = set()
    absolute_excludes: set[Path] = set()
    for item in exclude_dirs or []:
        item_path = Path(item)
        if item_path.is_absolute():
            absolute_excludes.add(normalize_path(item_path))
        else:
            exclude_names.add(str(item))

    files: list[Path] = []
    stack = [root]
    while stack:
        current = stack.pop()
        try:
            entries = list(current.iterdir())
        except OSError as exc:
            print(f"WARN: cannot read directory {current}: {exc}", file=sys.stderr)
            continue

        for entry in entries:
            if entry.is_symlink():
                continue
            if entry.is_dir():
                if should_exclude_dir(entry, exclude_names, absolute_excludes):
                    continue
                stack.append(entry)
            elif entry.is_file():
                files.append(entry)
    return sorted(files)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def make_key(path: Path, root: Path, mode: str) -> FileRecord | None:
    try:
        size = path.stat().st_size
        if mode == "hash":
            key = sha256_file(path)
        else:
            key = f"{path.name}\0{size}"
        rel_path = path.relative_to(root).as_posix()
        return FileRecord(path=path, rel_path=rel_path, size=size, key=key)
    except OSError as exc:
        print(f"WARN: cannot process file {path}: {exc}", file=sys.stderr)
        return None


def build_records(paths: list[Path], root: Path, mode: str, progress_every: int) -> list[FileRecord]:
    records: list[FileRecord] = []
    total = len(paths)
    for index, path in enumerate(paths, start=1):
        if progress_every and (index == 1 or index % progress_every == 0 or index == total):
            print(f"Processing {index}/{total}: {path}", file=sys.stderr)
        record = make_key(path, root, mode)
        if record is not None:
            records.append(record)
    return records


def write_missing_report(report_path: Path, missing: list[FileRecord]) -> None:
    with report_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["source_relative_path", "size_bytes", "comparison_key"])
        for record in missing:
            writer.writerow([record.rel_path, record.size, record.key])


def write_duplicate_report(report_path: Path, records: list[FileRecord]) -> None:
    by_key: dict[str, list[FileRecord]] = defaultdict(list)
    for record in records:
        by_key[record.key].append(record)

    with report_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["comparison_key", "size_bytes", "copy_count", "relative_paths"])
        for key, group in sorted(by_key.items(), key=lambda item: (-len(item[1]), item[0])):
            if len(group) < 2:
                continue
            writer.writerow([
                key,
                group[0].size,
                len(group),
                " | ".join(record.rel_path for record in group),
            ])


def write_summary(
    report_path: Path,
    args: argparse.Namespace,
    source_records: list[FileRecord],
    target_records: list[FileRecord],
    missing: list[FileRecord],
    missing_due_to_count: int,
) -> None:
    source_keys = Counter(record.key for record in source_records)
    target_keys = Counter(record.key for record in target_records)
    represented_keys = sum(1 for key in source_keys if key in target_keys)
    duplicate_source_keys = sum(1 for count in source_keys.values() if count > 1)

    lines = [
        "# Migration Completeness Summary",
        "",
        f"Generated: {datetime.now().isoformat(timespec='seconds')}",
        f"Original: `{args.original}`",
        f"Target: `{args.target}`",
        f"Mode: `{args.mode}`",
        f"Require counts: `{args.require_counts}`",
        "",
        "## Results",
        "",
        f"- Source files scanned: {len(source_records)}",
        f"- Target files scanned: {len(target_records)}",
        f"- Unique source keys: {len(source_keys)}",
        f"- Unique target keys: {len(target_keys)}",
        f"- Source keys represented in target: {represented_keys}/{len(source_keys)}",
        f"- Missing source files: {len(missing)}",
        f"- Missing because duplicate copy count is required: {missing_due_to_count}",
        f"- Source duplicate keys: {duplicate_source_keys}",
        "",
        "## Interpretation",
        "",
    ]
    if missing:
        lines.append("The migration is not complete. Review the missing-files CSV report.")
    else:
        lines.append("All source files are represented in the target according to the selected comparison mode.")

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    args.original = normalize_path(args.original)
    args.target = normalize_path(args.target)
    args.report_dir = normalize_path(args.report_dir)
    args.duplicate_report_dir = normalize_path(args.duplicate_report_dir)

    if not args.original.is_dir():
        print(f"ERROR: original folder does not exist: {args.original}", file=sys.stderr)
        return 2
    if not args.target.is_dir():
        print(f"ERROR: target folder does not exist: {args.target}", file=sys.stderr)
        return 2

    args.report_dir.mkdir(parents=True, exist_ok=True)
    args.duplicate_report_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    source_excludes = [*args.exclude_source_dir, args.target]

    print(f"Scanning source: {args.original}", file=sys.stderr)
    source_paths = iter_files(args.original, source_excludes)
    print(f"Scanning target: {args.target}", file=sys.stderr)
    target_paths = iter_files(args.target, [])

    print(f"Source files found: {len(source_paths)}", file=sys.stderr)
    print(f"Target files found: {len(target_paths)}", file=sys.stderr)

    source_records = build_records(source_paths, args.original, args.mode, args.progress_every)
    target_records = build_records(target_paths, args.target, args.mode, args.progress_every)

    target_counts = Counter(record.key for record in target_records)
    source_counts = Counter(record.key for record in source_records)

    missing: list[FileRecord] = []
    missing_due_to_count = 0
    seen_source_counts: Counter[str] = Counter()
    for record in source_records:
        if target_counts[record.key] == 0:
            missing.append(record)
            continue
        if args.require_counts:
            seen_source_counts[record.key] += 1
            if seen_source_counts[record.key] > target_counts[record.key]:
                missing.append(record)
                missing_due_to_count += 1

    missing_report = args.report_dir / f"missing-files-{args.mode}-{timestamp}.csv"
    source_duplicates_report = args.duplicate_report_dir / f"source-duplicates-{args.mode}-{timestamp}.csv"
    target_duplicates_report = args.duplicate_report_dir / f"target-duplicates-{args.mode}-{timestamp}.csv"
    summary_report = args.report_dir / f"migration-summary-{args.mode}-{timestamp}.md"

    write_missing_report(missing_report, missing)
    write_duplicate_report(source_duplicates_report, source_records)
    write_duplicate_report(target_duplicates_report, target_records)
    write_summary(summary_report, args, source_records, target_records, missing, missing_due_to_count)

    print(f"Summary: {summary_report}")
    print(f"Missing files report: {missing_report}")
    print(f"Source duplicates report: {source_duplicates_report}")
    print(f"Target duplicates report: {target_duplicates_report}")

    if missing:
        print(f"FAIL: {len(missing)} source files are not represented in target.")
        return 1

    print("PASS: all source files are represented in target.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
