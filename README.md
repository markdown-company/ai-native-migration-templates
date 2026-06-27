# migration-toolkit

The open-source toolkit behind Markdown.company's **"Converting Your Company to AI-First"** series (companion articles coming soon). These are the actual scripts and templates used to reorganize [StepUp Horse](https://stepuphorse.com) — a 5,548-file, 21 GB company — into an access-aware, AI-searchable Markdown vault, generalized for anyone to run.

## Related articles

Each tool maps to a deep-dive in the "Converting Your Company to AI-First" series (articles publishing on [markdown.company/blog](https://markdown.company/blog)).

| This repo | Article |
|---|---|
| `convert`, `convert_docx_to_md.py`, `convert_xls_to_md.py` | Office → Markdown conversion |
| `check_migration_completeness.py`, `safe_copy_with_log.py`, `make_file_inventory.py` | Hash-based validation |
| `exec_phase.py`, `plan-templates/` | Team-by-team rollout |
| `templates/frontmatter/` | Backlinks over frontmatter |
| `templates/pandoc/` | Kill Word — Pandoc + TeX PDFs |
| `templates/marp/` | MARP decks guide |
| `ocr_batch.py` | Cheap OCR to Markdown |

## What's in here

| Path | What it does |
|---|---|
| `convert` | Unified CLI: DOCX/DOC/XLS/XLSX/CSV/PPTX → Markdown |
| `src/convert_docx_to_md.py` | Word → Markdown (pandoc + LibreOffice for legacy `.doc`) |
| `src/convert_xls_to_md.py` | Excel → Markdown tables / summaries |
| `src/check_migration_completeness.py` | Hash-based validation — prove nothing got lost |
| `src/make_file_inventory.py` | Snapshot the source tree before you start |
| `src/safe_copy_with_log.py` | Copy-first, logged, never move |
| `src/exec_phase.py` | Phased, parallel copy executor (reads a copy-plan table) |
| `src/ocr_batch.py` | Batch PDF → Markdown via OCR |
| `plan-templates/` | Migration Plan, Folder Mapping, Copy Plan, Validation Checklist |
| `templates/frontmatter/` | Investor / relationship / project YAML schemas |
| `templates/pandoc/` | Letter, report, proposal + LaTeX theme |
| `templates/marp/` | Company MARP slide theme |

## Quickstart

```bash
# install uv (if not already installed)
# Linux/macOS:
curl -LsSf https://astral.sh/uv/install.sh | sh
# Windows (PowerShell):
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# verify
uv --version

# dependencies are isolated via uv
uv sync

# convert a document
uv run convert policy.docx -o policy.md
uv run convert leads.xls --summary -o leads.md

# snapshot, copy, then validate
uv run src/make_file_inventory.py /path/to/original --hash --output-dir "Migration Logs"
uv run src/safe_copy_with_log.py "Source/file.pptx" "Target/" --hash
uv run src/check_migration_completeness.py /path/to/original /path/to/reorganized --mode hash
```

## Status

Actively built out alongside the article series. Each deep-dive article documents the file(s) it teaches. See `../business/ai-migration-content-plan.md` and `../business/ai-migration-outlines.md`.

## License

MIT.
