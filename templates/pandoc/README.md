# Pandoc + TeX Templates

Branded PDF generation from Markdown using Pandoc and XeLaTeX.

## What's here

| File | Use |
|---|---|
| `company-theme.tex` | Brandable LaTeX template — edit the `EDIT` lines to rebrand every PDF |
| `doc-type.lua` | Lua filter — maps `documenttype:` frontmatter to template layout |
| `letter.md` | Sample business letter with `documenttype: letter` |
| `report.md` | Sample report with `documenttype: report` |


## Prerequisites

- [Pandoc](https://pandoc.org/) — universal document converter
- A TeX distribution with `xelatex` (e.g., [TeX Live](https://tug.org/texlive/), [BasicTeX](https://tug.org/texlive/), or [MikTeX](https://miktex.org/))

## How it works

One template handles letters AND reports. A single `documenttype:` field in frontmatter selects the layout:

| `documenttype:` | What renders |
|---|---|
| `letter` | Letter layout — sender block, recipient address, subject line |
| `report` | Report layout — centered title, subtitle, author, date, optional TOC |
| *(none)* | Body only |

A Lua filter (`doc-type.lua`) maps the field to the right template block. Write a letter → `documenttype: letter` → letter layout. Write a report → `documenttype: report` → report layout. Explicit, not inferred.

## How to use

```bash
pandoc letter.md -o letter.pdf \
  --pdf-engine=xelatex --template=company-theme.tex \
  --lua-filter=doc-type.lua
```

## Customizing

Edit the `EDIT` markers in `company-theme.tex` (fonts, colors, logo, layout). One change re-brands every PDF you generate.

See the companion article (coming soon) for the full guide.
