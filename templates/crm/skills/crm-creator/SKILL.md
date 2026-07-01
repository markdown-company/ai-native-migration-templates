---
name: crm-creator
description: Create new contacts and companies in a Markdown CRM with duplicate detection and company linking
---

## What I do

CREATES new person and company records in a Markdown-based CRM. Handles duplicate detection, company tag normalization, and dashboard regeneration.

## When to use me

- "Add contact John Doe from Acme Corp, john@acme.com"
- "Add company Acme Corp" or "Research stripe.com"
- Opencode automation call with signup data

## File Conventions

- Templates: `CRM/_templates/`
- Persons: `CRM/Persons/{First_Last}/{First_Last}.md`
- Companies: `CRM/Companies/{Company_Name}.md`
- Company association: Use **tags** (`CRM/Company_{Name}`), NOT wikilinks (people can have multiple/change companies)

## Workflow: Create Person

1. Read template from `CRM/_templates/Person.md`
2. Check for duplicates by email — if exists, return existing and stop
3. Create folder `CRM/Persons/{First_Last}/`, copy template
4. Populate frontmatter: name, email, title, phone, created/last_contact (today), stage (Lead), health_score (Unknown), preferred_channel (Email)
5. Add company tag: `CRM/Company_{Name}` (normalized: remove Inc, LLC, Corp)
6. If company doesn't exist, create it from `CRM/_templates/Company.md`
7. Regenerate dashboard: `python scripts/generate_dashboard.py`

## Workflow: Create Company

1. Read template from `CRM/_templates/Company.md`
2. Check existence by normalized name
3. Create file with name, website, created date, company tag
4. Optionally enrich with web search (description, employee count, industry)

## Stage Values

Lead → Demo → Trial → Negotiation → Closed Won → Closed Lost → Churned

## Must Not Do

- Do NOT overwrite existing contacts (return them instead)
- Do NOT use wikilinks for company association (use tags)
- Do NOT skip duplicate check
