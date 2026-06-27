#!/usr/bin/env python3
"""Batch-OCR a folder of PDFs into Markdown.

Part of the migration-toolkit (documented in M12 -- "Reclaim Dead PDFs: Cheap,
Powerful OCR to Markdown"). Walks a folder, runs each PDF through a pluggable
OCR backend, and writes a Markdown file beside the original. Copy-first: the
source PDF is never deleted unless you pass --replace-original. Every run emits
a CSV log so you can see what succeeded, what's low-confidence, and what failed.

Backends are pluggable. Three ship out of the box:

  dryrun    Writes a placeholder .md with no network and no dependencies.
            Good for testing the whole flow before spending API budget.

  tesseract Local, free, open-source route via pytesseract + pdf2image
            (lazy-imported; also needs the system `tesseract` and `poppler`).

  cloud     Generic per-page OCR HTTP API hook. Reads OCR_API_ENDPOINT and
            OCR_API_KEY from the environment so no vendor key is ever hardcoded.
            Point it at Textract / Document Intelligence / Vision, or any
            compliant gateway you build.

Add your own by subclassing OCRBackend and registering it in PROVIDERS.
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional


# --- Defaults ---------------------------------------------------------------
DEFAULT_LOG_DIR_NAME = "Migration Logs"
DEFAULT_CONFIDENCE_THRESHOLD = 0.8
PDF_SUFFIXES = {".pdf"}


# ===========================================================================
# Result type
# ===========================================================================
@dataclass
class OCRResult:
    """Outcome of OCR-ing a single PDF."""

    markdown: str = ""
    # Per-page confidence in [0.0, 1.0]. Empty list == backend didn't report.
    page_confidences: list[float] = field(default_factory=list)
    ok: bool = True
    error: str | None = None

    @property
    def mean_confidence(self) -> Optional[float]:
        if not self.page_confidences:
            return None
        return sum(self.page_confidences) / len(self.page_confidences)

    @property
    def pages(self) -> int:
        return len(self.page_confidences)


# ===========================================================================
# Backend interface + concrete providers
# ===========================================================================
class OCRBackend(ABC):
    """A pluggable OCR provider. Implement exactly one method."""

    name: str = "base"

    @abstractmethod
    def ocr(self, pdf_path: Path) -> OCRResult:
        """Read a PDF and return Markdown plus per-page confidences."""
        raise NotImplementedError


class DryRunBackend(OCRBackend):
    """Emits a placeholder Markdown file. Use to test the flow end-to-end."""

    name = "dryrun"

    def ocr(self, pdf_path: Path) -> OCRResult:
        stat = pdf_path.stat()
        placeholder = (
            f"# {pdf_path.stem}\n\n"
            f"> OCR dry-run placeholder. No provider configured.\n"
            f"> Source: `{pdf_path.name}` ({stat.st_size} bytes)\n\n"
            f"Run with `--provider tesseract` or `--provider cloud` to OCR for real.\n"
        )
        return OCRResult(markdown=placeholder, page_confidences=[1.0])


class TesseractBackend(OCRBackend):
    """Local OCR via pytesseract + pdf2image.

    Install once: `uv add pytesseract pdf2image`, plus the system binaries
    (`tesseract` and `poppler-utils`). No API key, no network.
    """

    name = "tesseract"

    def ocr(self, pdf_path: Path) -> OCRResult:
        try:
            import pdf2image  # type: ignore
            import pytesseract  # type: ignore
        except ImportError as exc:
            return OCRResult(
                ok=False,
                error=(
                    "tesseract backend needs `pytesseract` and `pdf2image` "
                    f"(plus system `tesseract` + `poppler`). Missing: {exc.name}"
                ),
            )

        try:
            images = pdf2image.convert_from_path(str(pdf_path))
        except Exception as exc:  # poppler missing / corrupt PDF
            return OCRResult(ok=False, error=f"pdf2image failed: {exc}")

        chunks: list[str] = [f"# {pdf_path.stem}\n"]
        confidences: list[float] = []
        for idx, image in enumerate(images, start=1):
            data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
            text = " ".join(word for word in data.get("text", []) if word.strip())
            # Tesseract reports per-word confidence (-1 == no text). Average the
            # real ones and normalise to [0,1].
            confs = [
                int(c)
                for c in data.get("conf", [])
                if str(c).lstrip("-").isdigit() and int(c) >= 0
            ]
            page_conf = (sum(confs) / len(confs) / 100.0) if confs else 0.0
            confidences.append(page_conf)
            chunks.append(f"\n## Page {idx}\n\n{text}\n")
        return OCRResult(markdown="".join(chunks), page_confidences=confidences)


class CloudAPIBackend(OCRBackend):
    """Generic cloud OCR hook. Sends the PDF to an HTTP endpoint and expects:

        POST {OCR_API_ENDPOINT}
        Authorization: Bearer {OCR_API_KEY}      # omitted if key is blank
        Content-Type:  application/pdf
        Body:          raw PDF bytes
        -> 200 JSON: {"markdown": "...", "confidences": [0.93, 0.88, ...]}

    Point OCR_API_ENDPOINT at AWS Textract, Azure Document Intelligence, Google
    Cloud Vision, or any compliant gateway you stand up. The key is read from
    the environment so it is never hardcoded in source.
    """

    name = "cloud"

    def __init__(self, endpoint: Optional[str], api_key: Optional[str]) -> None:
        self.endpoint = endpoint
        self.api_key = api_key

    def ocr(self, pdf_path: Path) -> OCRResult:
        if not self.endpoint:
            return OCRResult(
                ok=False,
                error="OCR_API_ENDPOINT not set. Export it (and OCR_API_KEY) first.",
            )
        try:
            import requests  # type: ignore
        except ImportError:
            return OCRResult(
                ok=False,
                error="cloud backend needs `requests`. Run `uv add requests` first.",
            )

        headers = {"Content-Type": "application/pdf"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        try:
            with pdf_path.open("rb") as handle:
                resp = requests.post(
                    self.endpoint, headers=headers, data=handle, timeout=120
                )
        except Exception as exc:
            return OCRResult(ok=False, error=f"request failed: {exc}")
        if resp.status_code != 200:
            return OCRResult(
                ok=False, error=f"HTTP {resp.status_code}: {resp.text[:200]}"
            )
        try:
            payload = resp.json()
        except ValueError:
            return OCRResult(ok=False, error="non-JSON response from OCR endpoint")
        markdown = str(payload.get("markdown", "")).strip()
        confidences = [float(c) for c in payload.get("confidences", [])]
        if not markdown:
            return OCRResult(ok=False, error="endpoint returned empty markdown")
        return OCRResult(markdown=markdown, page_confidences=confidences)


# Provider registry. Add your own backend here.
PROVIDERS: dict[str, Callable[[argparse.Namespace], OCRBackend]] = {
    "dryrun": lambda args: DryRunBackend(),
    "tesseract": lambda args: TesseractBackend(),
    "cloud": lambda args: CloudAPIBackend(
        endpoint=os.environ.get("OCR_API_ENDPOINT") or args.api_endpoint,
        api_key=os.environ.get("OCR_API_KEY") or args.api_key,
    ),
}


# ===========================================================================
# File discovery + rendering
# ===========================================================================
def walk_pdfs(root: Path) -> list[Path]:
    """Recursively collect PDFs (case-insensitive), skipping symlinks."""
    found: list[Path] = []
    stack = [root]
    while stack:
        current = stack.pop()
        try:
            entries = list(current.iterdir())
        except OSError as exc:
            print(f"WARN: cannot read {current}: {exc}", file=sys.stderr)
            continue
        for entry in entries:
            if entry.is_symlink():
                continue
            if entry.is_dir():
                stack.append(entry)
            elif entry.is_file() and entry.suffix.lower() in PDF_SUFFIXES:
                found.append(entry)
    return sorted(found)


def llm_cleanup(markdown: str) -> str:
    """Optional post-OCR cleanup via a vision LLM.

    Stub. Wire this to your LLM of choice (Claude / GPT-4o) with a prompt like
    "fix OCR errors, preserve structure, do not invent content." Returns the
    input unchanged until implemented -- enable via --llm-cleanup.
    """
    return markdown


def render_markdown(
    pdf_path: Path,
    result: OCRResult,
    backend_name: str,
    backlink_tag: Optional[str],
    do_llm_cleanup: bool,
) -> str:
    """Assemble the final Markdown: frontmatter, optional backlink, body."""
    body = llm_cleanup(result.markdown) if do_llm_cleanup else result.markdown
    lines = [
        "---",
        f'source_pdf: "{pdf_path.name}"',
        f'ocr_date: "{datetime.now().isoformat(timespec="seconds")}"',
        f"backend: {backend_name}",
    ]
    if result.mean_confidence is not None:
        lines.append(f"mean_confidence: {result.mean_confidence:.3f}")
    lines.append("---")
    header = "\n".join(lines) + "\n\n"
    if backlink_tag:
        header += f"> Reclaimed via OCR. See [[{backlink_tag}]].\n\n"
    return header + body


def classify(result: OCRResult, threshold: float) -> str:
    """Map a result to a log status: ok / low_confidence / error."""
    if not result.ok:
        return "error"
    if result.mean_confidence is not None and result.mean_confidence < threshold:
        return "low_confidence"
    return "ok"


# ===========================================================================
# CLI
# ===========================================================================
def parse_args() -> argparse.Namespace:
    script_path = Path(__file__).resolve()
    default_log_dir = script_path.parent / DEFAULT_LOG_DIR_NAME

    parser = argparse.ArgumentParser(
        description="Batch-OCR a folder of PDFs into Markdown.",
    )
    parser.add_argument("folder", type=Path, help="Folder of PDFs to OCR.")
    parser.add_argument(
        "--provider",
        choices=sorted(PROVIDERS),
        default="dryrun",
        help="OCR backend. Default: dryrun (no deps, no network).",
    )
    parser.add_argument(
        "--api-endpoint",
        default=None,
        help="Cloud OCR endpoint (or set OCR_API_ENDPOINT).",
    )
    parser.add_argument(
        "--api-key",
        default=None,
        help="Cloud OCR API key (or set OCR_API_KEY). Prefer the env var.",
    )
    parser.add_argument(
        "--replace-original",
        action="store_true",
        help="Delete the source PDF after a successful OCR. Destructive -- off by default.",
    )
    parser.add_argument(
        "--confidence-threshold",
        type=float,
        default=DEFAULT_CONFIDENCE_THRESHOLD,
        help=(
            "Mean confidence below this is flagged for review. "
            f"Default: {DEFAULT_CONFIDENCE_THRESHOLD}"
        ),
    )
    parser.add_argument(
        "--backlink-tag",
        default=None,
        help="Wiki-link tag to prepend (e.g. a project or entity). Feeds the graph (M6).",
    )
    parser.add_argument(
        "--llm-cleanup",
        action="store_true",
        help="Run an optional LLM cleanup pass on the raw OCR (stub unless wired).",
    )
    parser.add_argument(
        "--log-dir",
        type=Path,
        default=default_log_dir,
        help=f"Directory for the run log. Default: {default_log_dir}",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List planned files without OCR-ing or writing anything.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Stop after N files (0 = no limit). Handy for test batches.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = args.folder.expanduser().resolve()

    if not root.is_dir():
        print(f"ERROR: folder does not exist: {root}", file=sys.stderr)
        return 2

    pdfs = walk_pdfs(root)
    if args.limit:
        pdfs = pdfs[: args.limit]

    total = len(pdfs)
    print(f"Found {total} PDF(s) under {root}", file=sys.stderr)
    if args.dry_run:
        for path in pdfs:
            print(f"  [plan] {path}")
        return 0
    if not pdfs:
        return 0

    backend = PROVIDERS[args.provider](args)
    log_dir = args.log_dir.expanduser().resolve()
    log_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    log_path = log_dir / f"ocr-batch-{backend.name}-{timestamp}.csv"

    counts = {"ok": 0, "low_confidence": 0, "error": 0}
    with log_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "relative_path",
                "output_path",
                "status",
                "mean_confidence",
                "pages",
                "elapsed_seconds",
                "error",
            ]
        )
        for idx, pdf_path in enumerate(pdfs, start=1):
            started = time.monotonic()
            print(f"[{idx}/{total}] {pdf_path.name}", file=sys.stderr)
            result = backend.ocr(pdf_path)
            elapsed = time.monotonic() - started
            status = classify(result, args.confidence_threshold)

            out_rel = ""
            if result.ok:
                md_path = pdf_path.with_suffix(".md")
                rendered = render_markdown(
                    pdf_path,
                    result,
                    backend.name,
                    args.backlink_tag,
                    args.llm_cleanup,
                )
                md_path.write_text(rendered, encoding="utf-8")
                if args.replace_original:
                    try:
                        pdf_path.unlink()
                    except OSError as exc:
                        status = "error"
                        result.error = (
                            f"wrote .md but could not delete source: {exc}"
                        )
                out_rel = md_path.relative_to(root).as_posix()

            counts[status] += 1
            writer.writerow(
                [
                    pdf_path.relative_to(root).as_posix(),
                    out_rel,
                    status,
                    f"{result.mean_confidence:.3f}" if result.mean_confidence is not None else "",
                    result.pages,
                    f"{elapsed:.2f}",
                    result.error or "",
                ]
            )
            handle.flush()

    print(
        f"\nDone: {counts['ok']} ok, {counts['low_confidence']} low-confidence, "
        f"{counts['error']} error(s).",
        file=sys.stderr,
    )
    print(f"Log: {log_path}", file=sys.stderr)
    return 0 if counts["error"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
