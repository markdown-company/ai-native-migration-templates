# Pandoc + TeX Templates

Branded PDF generation from Markdown using Pandoc and XeLaTeX.

## What's here

| File | Use |
|---|---|
| `company-theme.tex` | Brandable LaTeX template — edit the `EDIT` lines to rebrand every PDF |
| `letter.md` | Sample business letter |
| `report.md` | Sample report with title block, TOC, tables |
| `justfile` | `just` recipes for one-command PDF builds |

## Prerequisites

- [Pandoc](https://pandoc.org/) — universal document converter
- A TeX distribution with `xelatex` (e.g., [TeX Live](https://tug.org/texlive/), [BasicTeX](https://tug.org/texlive/), or [MikTeX](https://miktex.org/))
- Optional: [just](https://github.com/casey/just) — command runner (`just pdf letter.md`)

## How to use

```bash
# via just (recommended)
just pdf letter.md   # → letter.pdf
just pdf report.md   # → report.pdf

# or raw pandoc
pandoc letter.md -o letter.pdf \
  --pdf-engine=xelatex --template=company-theme.tex
```

## Customizing

Edit the `EDIT` markers in `company-theme.tex` (fonts, colors, logo, layout). One change re-brands every PDF you generate.

See the companion article (coming soon) for the full guide.
