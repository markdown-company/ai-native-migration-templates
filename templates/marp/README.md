# MARP Templates

Branded slide deck templates powered by [MARP](https://marpit.marp.app/).

## What's here

| File | Use |
|---|---|
| `company-theme.css` | Brandable MARP theme — edit 6 CSS variables to re-skin every deck |
| `example-deck.md` | Sample deck using the theme (Q3 board update) |

## Prerequisites

- [MARP](https://marp.app/) — VS Code extension, CLI, or Obsidian plugin
- The `company-theme.css` file next to your deck (or in a shared theme folder)

## How to use

1. Drop `company-theme.css` next to your `.md` deck (or configure MARP's `themeSet`).
2. Add theme frontmatter to your deck:
   ```yaml
   ---
   marp: true
   theme: company-theme
   paginate: true
   ---
   ```
3. Customize the 6 `/* EDIT */` lines in `company-theme.css` to match your brand.
4. Write slides in Markdown — every deck uses the same brand.

See the companion article (coming soon) for the full guide.
