#!/usr/bin/env python3
"""Convert DOCX/DOC files to Markdown using pandoc.

For .doc files, uses LibreOffice for conversion to .docx first.

Usage:
    uv run convert_docx_to_md.py input.docx -o output.md
    uv run convert_docx_to_md.py input.doc                          # prints to stdout
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Convert DOCX/DOC to Markdown.")
    parser.add_argument("input", type=Path, help="Input .docx or .doc file")
    parser.add_argument("-o", "--output", type=Path, default=None, help="Output .md file (default: stdout)")
    parser.add_argument(
        "--pandoc-path",
        type=Path,
        default=None,
        help="Path to pandoc binary (default: auto-detect from PATH)",
    )
    parser.add_argument(
        "--libreoffice-path",
        type=Path,
        default=None,
        help="Path to LibreOffice binary (default: auto-detect from PATH)",
    )
    parser.add_argument(
        "--wrap",
        choices=("none", "auto", "preserve"),
        default="none",
        help="Pandoc --wrap mode (default: none, single long lines)",
    )
    parser.add_argument(
        "--extract-media",
        type=Path,
        default=None,
        help="Directory to extract embedded images into (passed to pandoc --extract-media)",
    )
    return parser.parse_args()


def resolve_binary(name: str, flag_path: Path | None) -> Path:
    if flag_path is not None:
        return flag_path
    resolved = shutil.which(name)
    if resolved is None:
        print(f"ERROR: {name} not found on PATH. Install it or use --{name.replace('_', '-')}-path.", file=sys.stderr)
        raise SystemExit(2)
    return Path(resolved)


def convert_with_pandoc(input_path: Path, output_path: Path | None, pandoc_path: Path, wrap: str, extract_media: Path | None = None) -> int:
    cmd = [
        str(pandoc_path),
        str(input_path),
        "-f", "docx",
        "-t", "markdown",
        "--wrap", wrap,
    ]
    if extract_media is not None:
        cmd.append(f"--extract-media={extract_media}")
    if output_path is None:
        result = subprocess.run(cmd, capture_output=True, text=True)
    else:
        result = subprocess.run(cmd, capture_output=True)

    if result.returncode != 0:
        print(f"ERROR: pandoc failed:\n{result.stderr}", file=sys.stderr)
        return result.returncode

    if output_path is None:
        sys.stdout.write(result.stdout)
    else:
        output_path.write_bytes(result.stdout)
        print(f"Written: {output_path}")

    return 0


def main() -> int:
    args = parse_args()

    if not args.input.is_file():
        print(f"ERROR: input file not found: {args.input}", file=sys.stderr)
        return 2

    ext = args.input.suffix.lower()
    if ext not in (".docx", ".doc"):
        print(f"ERROR: expected .docx or .doc file, got: {ext}", file=sys.stderr)
        return 2

    pandoc = resolve_binary("pandoc", args.pandoc_path)

    if ext == ".docx":
        return convert_with_pandoc(args.input, args.output, pandoc, args.wrap, args.extract_media)

    libreoffice = resolve_binary("libreoffice", args.libreoffice_path)

    with tempfile.TemporaryDirectory() as tmp:
        cmd = [
            str(libreoffice),
            "--headless",
            "--convert-to", "docx",
            "--outdir", tmp,
            str(args.input),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"ERROR: LibreOffice conversion failed:\n{result.stderr}", file=sys.stderr)
            return 2
        docx_files = list(Path(tmp).glob("*.docx"))
        if not docx_files:
            print("ERROR: LibreOffice did not produce a .docx output", file=sys.stderr)
            return 2
        return convert_with_pandoc(docx_files[0], args.output, pandoc, args.wrap, args.extract_media)


if __name__ == "__main__":
    raise SystemExit(main())
