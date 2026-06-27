#!/usr/bin/env python3
"""Copy files or folders into the reorganization tree and log each copy.

This avoids destructive moves and keeps a simple migration log. Existing files
are not overwritten unless --overwrite is provided.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import shutil
import sys
from datetime import datetime
from pathlib import Path


CHUNK_SIZE = 1024 * 1024


def parse_args() -> argparse.Namespace:
    default_log_dir = Path("Migration Logs")

    parser = argparse.ArgumentParser(description="Safely copy files/folders and log the operation.")
    parser.add_argument("source", type=Path, help="Source file or folder to copy.")
    parser.add_argument("destination", type=Path, help="Destination file or folder.")
    parser.add_argument(
        "--log-dir",
        type=Path,
        default=default_log_dir,
        help=f"Directory for copy logs. Default: {default_log_dir}",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned copies without copying files.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing destination files.",
    )
    parser.add_argument(
        "--hash",
        action="store_true",
        help="Log SHA-256 hashes after copy. Slower but useful for audit.",
    )
    return parser.parse_args()


def normalize(path: Path) -> Path:
    return path.expanduser().resolve()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def planned_copies(source: Path, destination: Path) -> list[tuple[Path, Path]]:
    if source.is_file():
        if destination.exists() and destination.is_dir():
            return [(source, destination / source.name)]
        return [(source, destination)]

    if not source.is_dir():
        raise ValueError(f"source is neither file nor folder: {source}")

    copies: list[tuple[Path, Path]] = []
    target_root = destination / source.name if destination.exists() and destination.is_dir() else destination
    for path in sorted(source.rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue
        copies.append((path, target_root / path.relative_to(source)))
    return copies


def write_log(log_path: Path, rows: list[list[str]]) -> None:
    with log_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "timestamp",
            "status",
            "source",
            "destination",
            "size_bytes",
            "source_sha256",
            "destination_sha256",
            "message",
        ])
        writer.writerows(rows)


def main() -> int:
    args = parse_args()
    source = normalize(args.source)
    destination = normalize(args.destination)
    log_dir = normalize(args.log_dir)

    if not source.exists():
        print(f"ERROR: source does not exist: {source}", file=sys.stderr)
        return 2

    try:
        copies = planned_copies(source, destination)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"copy-log-{timestamp}.csv"
    rows: list[list[str]] = []

    print(f"Planned file copies: {len(copies)}")
    if args.dry_run:
        for src, dst in copies:
            print(f"DRY RUN: {src} -> {dst}")
            rows.append([datetime.now().isoformat(timespec="seconds"), "dry-run", str(src), str(dst), "", "", "", "not copied"])
        write_log(log_path, rows)
        print(f"Dry-run log written: {log_path}")
        return 0

    failures = 0
    for src, dst in copies:
        now = datetime.now().isoformat(timespec="seconds")
        try:
            if dst.exists() and not args.overwrite:
                rows.append([now, "skipped", str(src), str(dst), str(src.stat().st_size), "", "", "destination exists"])
                failures += 1
                continue

            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            src_hash = sha256_file(src) if args.hash else ""
            dst_hash = sha256_file(dst) if args.hash else ""
            status = "copied"
            message = ""
            if args.hash and src_hash != dst_hash:
                status = "hash-mismatch"
                message = "source and destination hashes differ"
                failures += 1
            rows.append([now, status, str(src), str(dst), str(src.stat().st_size), src_hash, dst_hash, message])
        except OSError as exc:
            rows.append([now, "error", str(src), str(dst), "", "", "", str(exc)])
            failures += 1

    write_log(log_path, rows)
    print(f"Copy log written: {log_path}")
    if failures:
        print(f"Completed with {failures} skipped/error/hash-mismatch entries.")
        return 1
    print("Copy completed successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
