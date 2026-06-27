#!/usr/bin/env python3
"""Create a CSV inventory of files for migration review.

Use this before and after migration to produce auditable file manifests. Hashing
is optional because the full folder is large; enable it when accuracy matters.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from datetime import datetime
from pathlib import Path


CHUNK_SIZE = 1024 * 1024


def parse_args() -> argparse.Namespace:
    default_root = Path.cwd()
    default_output_dir = Path("Migration Logs")

    parser = argparse.ArgumentParser(description="Create a CSV file inventory.")
    parser.add_argument(
        "--root",
        type=Path,
        default=default_root,
        help=f"Folder to inventory. Default: {default_root}",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=default_output_dir,
        help=f"Directory for inventory CSV. Default: {default_output_dir}",
    )
    parser.add_argument(
        "--hash",
        action="store_true",
        help="Include SHA-256 hashes. Slower but best for audit/duplicate checks.",
    )
    parser.add_argument(
        "--exclude-dir",
        action="append",
        default=[],
        help="Directory name or absolute path to exclude. Can be repeated. No default.",
    )
    parser.add_argument(
        "--progress-every",
        type=int,
        default=500,
        help="Print progress every N files. Use 0 to disable.",
    )
    return parser.parse_args()


def normalize(path: Path) -> Path:
    return path.expanduser().resolve()


def is_excluded(path: Path, exclude_names: set[str], absolute_excludes: set[Path]) -> bool:
    if path.name in exclude_names:
        return True
    try:
        return path.resolve() in absolute_excludes
    except OSError:
        return False


def iter_files(root: Path, excludes: list[str]) -> list[Path]:
    exclude_names: set[str] = set()
    absolute_excludes: set[Path] = set()
    for exclude in excludes:
        exclude_path = Path(exclude)
        if exclude_path.is_absolute():
            absolute_excludes.add(normalize(exclude_path))
        else:
            exclude_names.add(exclude)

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
                if not is_excluded(entry, exclude_names, absolute_excludes):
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


def main() -> int:
    args = parse_args()
    root = normalize(args.root)
    output_dir = normalize(args.output_dir)

    if not root.is_dir():
        print(f"ERROR: root folder does not exist: {root}", file=sys.stderr)
        return 2

    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    hash_suffix = "hash" if args.hash else "nohash"
    output_path = output_dir / f"file-inventory-{hash_suffix}-{timestamp}.csv"

    files = iter_files(root, args.exclude_dir)
    total = len(files)
    columns = ["relative_path", "size_bytes", "mtime_iso", "sha256"]

    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        for index, path in enumerate(files, start=1):
            if args.progress_every and (index == 1 or index % args.progress_every == 0 or index == total):
                print(f"Inventory {index}/{total}: {path}", file=sys.stderr)
            try:
                stat = path.stat()
                digest = sha256_file(path) if args.hash else ""
                writer.writerow([
                    path.relative_to(root).as_posix(),
                    stat.st_size,
                    datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds"),
                    digest,
                ])
            except OSError as exc:
                print(f"WARN: cannot inventory file {path}: {exc}", file=sys.stderr)

    print(f"Inventory written: {output_path}")
    print(f"Files inventoried: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
