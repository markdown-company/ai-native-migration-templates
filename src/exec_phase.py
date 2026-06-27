#!/usr/bin/env python3
"""exec_phase.py — generalized copy-plan executor.

Reads a copy-plan markdown table (Source -> Destination -> Action),
performs copy-first operations (NEVER moves), logs each action, is
idempotent (skips existing destinations), and prints a summary.

All paths come from CLI flags. There are no company-specific defaults:
this script works for any migration whose plan is written as a markdown
table.

Copy-plan table format (columns matched by header name, order-independent):

    | # | Source              | Destination        | Action             | Notes |
    |---|---------------------|--------------------|--------------------|-------|
    | 1 | `HR/contracts.pdf`  | `Legal/Contracts/` | copy               | ...   |
    | 2 | `Sales/leads.xls`   | `CRM/leads.md`     | convert --summary  | ...   |
    | 3 | `OldApp/`          | `Products/Legacy/` | copy folder        | ...   |
    | 4 | `scratch/draft.doc` | `02-Vault/`        | skip               | ...   |

Action values are matched case-insensitively by keyword:
    - "skip"            -> log only, do nothing
    - "convert"         -> convert source to destination .md via --convert
                            (extra flags like --summary parsed from the cell)
    - "copy folder"     -> copy entire directory tree into destination parent
    - "copy" (default)  -> copy a single file

Destination semantics:
    - Ends with "/" or is an existing directory -> "into folder":
        * copy        -> dst / src.name
        * copy folder -> dst / src.name
        * convert     -> dst / (src.stem + ".md")
    - Otherwise the destination is treated as the explicit target path.

Usage:
    python3 exec_phase.py \\
        --plan "Copy Plan.md" \\
        --src-root /source/root \\
        --dst-root /target/root \\
        --convert ./convert \\
        [--log-dir ./logs] \\
        [--section "2f: Legal cluster"] \\
        [--dry-run] \\
        [--timeout 120]

Exit code: 0 on success, 1 if any error or missing source is encountered.
"""
from __future__ import annotations

import argparse
import csv
import re
import shlex
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


# ─────────────────────────────────────────────────────────────────────────────
# Markdown table parsing
# ─────────────────────────────────────────────────────────────────────────────

_TABLE_ROW = re.compile(r"^\s*\|(.*)\|\s*$")
_HEADER_KEYS = ("source", "destination", "action")


def _cell(value: str) -> str:
    """Strip backticks, surrounding whitespace, and trailing slashes from a cell."""
    v = value.strip().strip("`").strip()
    return v


def _is_separator_row(line: str) -> bool:
    inner = _TABLE_ROW.match(line)
    if not inner:
        return False
    body = inner.group(1)
    return bool(re.match(r"^\s*:?-{3,}", body)) or bool(
        re.match(r"^[\s\-:|]+$", body)
    )


def parse_plan(plan_path: Path, section: str | None = None):
    """Yield dicts: {section, source, destination, action, notes, lineno}.

    If `section` is given, only rows under a `## <section>` heading whose
    title starts with that string are returned (case-insensitive).
    """
    text = plan_path.read_text(encoding="utf-8")
    lines = text.splitlines()

    # Pre-walk: build a map of lineno -> current section title.
    section_at: dict[int, str] = {}
    current = ""
    for i, line in enumerate(lines):
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            current = m.group(1).strip()
        section_at[i] = current

    section_filter = section.strip().lower() if section else None

    header_idx: dict[str, int] | None = None
    results = []

    for i, line in enumerate(lines):
        if section_filter:
            if section_at[i].lower() != section_filter and not section_at[i].lower().startswith(section_filter):
                # Still need to allow header rows inside the chosen section.
                # But if we're not in the section, skip table parsing here.
                header_idx = None
                continue

        m = _TABLE_ROW.match(line)
        if not m:
            # A blank line or non-table line ends the current table.
            header_idx = None
            continue

        cells = [c.strip() for c in m.group(1).split("|")]

        if _is_separator_row(line):
            # Separator follows a header; just skip.
            continue

        if header_idx is None:
            # Candidate header. Detect by presence of header keywords.
            lowered = [c.lower() for c in cells]
            if all(any(key in cell for cell in lowered) for key in _HEADER_KEYS):
                header_idx = {}
                for idx, name in enumerate(lowered):
                    for key in _HEADER_KEYS:
                        if key in name and key not in header_idx:
                            header_idx[key] = idx
                # Require a Notes column too if present.
                for idx, name in enumerate(lowered):
                    if "note" in name:
                        header_idx["notes"] = idx
            continue

        # Data row.
        if len(cells) <= max(header_idx.values()):
            continue

        def grab(key: str) -> str:
            idx = header_idx.get(key)
            return _cell(cells[idx]) if idx is not None and idx < len(cells) else ""

        src = grab("source")
        dst = grab("destination")
        act = grab("action")
        notes = grab("notes")
        if not src or not dst:
            continue
        results.append(
            {
                "section": section_at[i],
                "source": src,
                "destination": dst,
                "action": act,
                "notes": notes,
                "lineno": i + 1,
            }
        )

    return results


# ─────────────────────────────────────────────────────────────────────────────
# Action parsing
# ─────────────────────────────────────────────────────────────────────────────


def classify_action(raw: str) -> tuple[str, list[str]]:
    """Return (kind, extra_args) from an action cell.

    kind is one of: skip, convert, copyfolder, copy.
    extra_args holds flags (e.g. ["--summary"]) for convert.
    """
    text = raw.lower().strip()
    if "skip" in text:
        return "skip", []

    if "convert" in text:
        # Extract --flag and --flag value tokens from the original cell.
        tokens = shlex.split(raw)
        extras: list[str] = []
        i = 0
        while i < len(tokens):
            tok = tokens[i]
            if tok.startswith("--"):
                extras.append(tok)
                if i + 1 < len(tokens) and not tokens[i + 1].startswith("--"):
                    extras.append(tokens[i + 1])
                    i += 2
                    continue
            i += 1
        return "convert", extras

    if "folder" in text:
        return "copyfolder", []

    return "copy", []


# ─────────────────────────────────────────────────────────────────────────────
# Path resolution
# ─────────────────────────────────────────────────────────────────────────────


def resolve_paths(src_rel: str, dst_rel: str, kind: str,
                  src_root: Path, dst_root: Path):
    """Resolve absolute source and destination Path objects for an action."""
    src = (src_root / src_rel).resolve() if not Path(src_rel).is_absolute() else Path(src_rel)

    dst_rel_clean = dst_rel.rstrip("/\\")
    dst_is_into = dst_rel.endswith(("/", "\\")) or (
        (dst_root / dst_rel_clean).exists() and (dst_root / dst_rel_clean).is_dir()
    )
    dst_parent = (dst_root / dst_rel_clean) if not Path(dst_rel_clean).is_absolute() else Path(dst_rel_clean)

    if kind == "copyfolder":
        # copytree target: dst_parent / src.name
        return src, dst_parent

    if dst_is_into:
        if kind == "convert":
            md = dst_parent / f"{src.stem}.md"
            return src, md
        return src, dst_parent / src.name

    # Explicit destination path.
    return src, dst_parent


# ─────────────────────────────────────────────────────────────────────────────
# Operations
# ─────────────────────────────────────────────────────────────────────────────


class Runner:
    def __init__(self, convert: Path, timeout: int, dry_run: bool, log_writer):
        self.convert = convert
        self.timeout = timeout
        self.dry_run = dry_run
        self.log_writer = log_writer
        self.stats = {"copied": 0, "converted": 0, "skipped": 0,
                      "missing": 0, "errors": 0}

    def _log(self, action: str, src, dst, status: str, detail: str = ""):
        self.log_writer.writerow([
            datetime.now(timezone.utc).isoformat(timespec="seconds"),
            action, str(src), str(dst), status, detail,
        ])
        if self.dry_run:
            print(f"  [dry-run] {action:11s} {status:8s} {src} -> {dst}")
        else:
            print(f"  {action:11s} {status:8s} {src} -> {dst}")

    def copy_file(self, src: Path, dst: Path):
        if not src.exists() or not src.is_file():
            self._log("copy", src, dst, "missing", "source not found")
            self.stats["missing"] += 1
            return
        if dst.exists():
            self._log("copy", src, dst, "skipped", "destination exists")
            self.stats["skipped"] += 1
            return
        if not self.dry_run:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        self._log("copy", src, dst, "copied")
        self.stats["copied"] += 1

    def copy_folder(self, src: Path, dst: Path):
        if not src.exists() or not src.is_dir():
            self._log("copyfolder", src, dst, "missing", "source dir not found")
            self.stats["missing"] += 1
            return
        target = dst / src.name
        if target.exists():
            self._log("copyfolder", src, target, "skipped", "destination exists")
            self.stats["skipped"] += 1
            return
        if not self.dry_run:
            dst.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src, target)
        self._log("copyfolder", src, target, "copied")
        self.stats["copied"] += 1

    def convert_file(self, src: Path, dst: Path, extra_args: list[str]):
        if not src.exists() or not src.is_file():
            self._log("convert", src, dst, "missing", "source not found")
            self.stats["missing"] += 1
            return
        if dst.exists():
            self._log("convert", src, dst, "skipped", "destination exists")
            self.stats["skipped"] += 1
            return
        cmd = [str(self.convert), str(src), "-o", str(dst)] + extra_args
        if self.dry_run:
            self._log("convert", src, dst, "would-convert", shlex.join(cmd))
            self.stats["converted"] += 1
            return
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
            result = subprocess.run(
                cmd, capture_output=True, text=True,
                timeout=self.timeout, check=False,
            )
        except subprocess.TimeoutExpired:
            self._log("convert", src, dst, "error", f"timeout after {self.timeout}s")
            self.stats["errors"] += 1
            return
        except Exception as e:
            self._log("convert", src, dst, "error", str(e)[:200])
            self.stats["errors"] += 1
            return

        if result.returncode == 0:
            self._log("convert", src, dst, "converted")
            self.stats["converted"] += 1
        else:
            self._log("convert", src, dst, "error",
                      (result.stderr or result.stdout or "").strip()[:200])
            self.stats["errors"] += 1

    def skip(self, src, dst, note: str = ""):
        self._log("skip", src, dst, "skipped", note)
        self.stats["skipped"] += 1

    def run_row(self, row: dict, src_root: Path, dst_root: Path):
        kind, extras = classify_action(row["action"])
        try:
            if kind == "skip":
                self.skip(row["source"], row["destination"],
                          row.get("notes", "") or "skip action")
                return
            src, dst = resolve_paths(row["source"], row["destination"],
                                     kind, src_root, dst_root)
            if kind == "copy":
                self.copy_file(src, dst)
            elif kind == "copyfolder":
                self.copy_folder(src, dst)
            elif kind == "convert":
                self.convert_file(src, dst, extras)
        except Exception as e:
            self._log(kind, row["source"], row["destination"],
                      "error", f"{type(e).__name__}: {str(e)[:200]}")
            self.stats["errors"] += 1


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="exec_phase.py",
        description="Execute a copy-plan markdown table. Copy-first, idempotent, "
                    "logged. Never moves files.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("--plan", required=True, type=Path,
                   help="Path to the copy-plan markdown file.")
    p.add_argument("--src-root", type=Path, default=Path.cwd(),
                   help="Root for resolving relative source paths (default: cwd).")
    p.add_argument("--dst-root", type=Path, default=Path.cwd(),
                   help="Root for resolving relative destination paths (default: cwd).")
    p.add_argument("--convert", type=Path, default=Path("convert"),
                   help="Path to the convert CLI used for 'convert' actions.")
    p.add_argument("--log-dir", type=Path, default=Path("Migration Logs"),
                   help="Directory for the CSV execution log (default: ./Migration Logs).")
    p.add_argument("--section", default=None,
                   help="Only run rows under a ## heading that starts with this "
                        "string (case-insensitive). Useful for running one chunk.")
    p.add_argument("--timeout", type=int, default=120,
                   help="Per-conversion timeout in seconds (default: 120).")
    p.add_argument("--dry-run", action="store_true",
                   help="Parse and report actions without writing anything.")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)

    if not args.plan.exists():
        print(f"ERROR: plan file not found: {args.plan}", file=sys.stderr)
        return 2

    rows = parse_plan(args.plan, section=args.section)
    if not rows:
        print(f"No matching rows found in {args.plan}"
              + (f" for section '{args.section}'" if args.section else "")
              + ".", file=sys.stderr)
        return 2

    # Prepare log (skip filesystem writes entirely in dry-run).
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    label = re.sub(r"[^A-Za-z0-9._-]", "_",
                   args.section.strip()) if args.section else "phase"
    log_path = args.log_dir / f"exec-{label}-{timestamp}.csv"

    if args.dry_run:
        log_handle = None
        log_writer = csv.writer(sys.stdout)  # throwaway; runner also prints
        # Re-open as a no-op writer that does nothing to disk.
        class _Null:
            def writerow(self, _row): pass
        log_writer = _Null()
    else:
        args.log_dir.mkdir(parents=True, exist_ok=True)
        log_handle = open(log_path, "w", newline="", encoding="utf-8")
        log_writer = csv.writer(log_handle)
        log_writer.writerow(["timestamp", "action", "source",
                             "destination", "status", "detail"])

    runner = Runner(
        convert=args.convert,
        timeout=args.timeout,
        dry_run=args.dry_run,
        log_writer=log_writer,
    )

    src_root = args.src_root.resolve()
    dst_root = args.dst_root.resolve()

    print("=" * 60)
    print(f"Plan:    {args.plan}")
    print(f"Source:  {src_root}")
    print(f"Target:  {dst_root}")
    if args.section:
        print(f"Section: {args.section}")
    print(f"Rows:    {len(rows)}")
    if args.dry_run:
        print("Mode:    DRY RUN (no filesystem writes)")
    print("=" * 60)

    for i, row in enumerate(rows, start=1):
        runner.run_row(row, src_root, dst_root)

    if not args.dry_run:
        log_handle.close()

    s = runner.stats
    print()
    print(f"  Copied:    {s['copied']}")
    print(f"  Converted: {s['converted']}")
    print(f"  Skipped:   {s['skipped']}")
    print(f"  Missing:   {s['missing']}")
    print(f"  Errors:    {s['errors']}")
    if not args.dry_run:
        print()
        print(f"Log: {log_path}")

    if s["errors"] or s["missing"]:
        print()
        print("Completed with errors. Check the log.")
        return 1

    print()
    print("Completed successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
