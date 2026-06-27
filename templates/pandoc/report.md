---
# report.md — sample Markdown report rendered through company-theme.tex
#
# Build it:
#     just pdf report.md
# or raw Pandoc:
#     pandoc report.md -o report.pdf \
#       --pdf-engine=xelatex --template=company-theme.tex
#
# Reports benefit from a title block + table of contents. The variables
# below are read by company-theme.tex. Adjust to taste.
# Tip: pass -V toc=true on the CLI, or keep `toc: true` here.

template: company-theme
documenttype: report

title: "Q3 Operations Report"
subtitle: "Vault, Pipeline, and Migration Progress"
company: "Acme"
author: "Jordan Reyes"
date: "2026-06-24"

toc: true
toc-depth: 2
---

## Executive Summary

The migration is on track. 100% of the legacy Office archive is converted and hash-validated; zero files lost. Reporting time is down 80% week-over-week now that summaries generate from the vault directly.

## By the Numbers

| Metric          | Last Q    | This Q    | Change |
| --------------- | --------- | --------- | ------ |
| ARR             | $1.2M     | $1.8M     | +50%   |
| Churn           | 4.1%      | 2.3%      | -44%   |
| Docs in vault   | 612       | 1,389     | +127%  |
| Reporting hours | 14/wk     | 3/wk      | -79%   |

## What Worked

- **Copy-first migration.** Every chunk validated before approval; a failed chunk cost nothing to discard.
- **One template, every output.** Letters, reports, and decks pull from the same brand tokens.
- **Backlinks over metadata.** The relationship graph is the default glue; frontmatter only where a dashboard needs it.

## Risks

The OCR phase for the 400 scanned contracts has not started. We recommend stabilizing the folder structure for one more sprint before introducing reclaimed documents, so the AI searches a static target.

## Next Quarter

- Green-light the OCR pipeline.
- Rebrand the outgoing document set in one pass (one template edit).
- Wire the app and website repos into the vault via symlinks so the AI reads the product, not the docs about it.
