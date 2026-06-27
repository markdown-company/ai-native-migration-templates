# Frontmatter Schemas

YAML frontmatter templates for relationship tracking in a Markdown vault.

## What's here

| File | Use |
|---|---|
| `investor.md` | Investor CRM — company + person schemas with pipeline fields |
| `relationship.md` | Lightweight CRM with backlinks-first approach (no YAML by default) |
| `project.md` | Single-field project tag shared across a project folder |

## How to use

Copy the schema you need into your vault. Edit the fields to match your workflow.

- **Investor**: for fundraising pipelines — `status`, `stage`, `last_contact`, `next_action`, `owner`
- **Relationship**: for customers, partners, vendors — status in the body, not YAML
- **Project**: one `project: name` tag per folder, inherited by every file

## Philosophy

Backlinks first, frontmatter only where a dashboard or filter needs it. See the companion article (coming soon) for the full reasoning.
