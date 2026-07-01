---
name: crm-quick-update
description: Use this mode for creating new contacts, companies, or setting up linked person+company records in the CRM.
---

## What I do

Fast, frictionless updates to existing CRM contacts — logging calls, emails, transcripts, and updating fields in seconds.

## File Conventions

- Persons: `CRM/Persons/{First_Last}/{First_Last}.md`
- Interaction template: `CRM/_templates/Interaction.md`
- Interaction file: `CRM/Persons/{First_Last}/{YYYY-MM-DD}_{TYPE}.md`
- Date format: YYYY-MM-DD
- Interaction types: TRANSCRIPT, EMAIL, CALL, NOTE

## Workflow

1. Identify person by name or email — if not found, ask or suggest crm-creator
2. Read interaction template, create interaction file with 2-3 sentence summary + action items
3. Update person file: append to Interaction Log, update `last_contact`, update `stage` if signaled
4. Regenerate dashboard: `python scripts/generate_dashboard.py`

## Stage Change Detection

| Signal | New Stage |
|--------|-----------|
| "ready to buy" / "send contract" | Negotiation |
| "want to try it" / "start trial" | Trial |
| "not interested" / "going with competitor" | Closed Lost |
| "signed" / "excited to start" | Closed Won |

## Must Not Do

- Do NOT create new contacts (use crm-creator instead)
- Do NOT create company pages (use crm-creator instead)
