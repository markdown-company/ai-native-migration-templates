# README

Pragmatic notes on how the AmpereBrain CRM is structured, how the current system works, and how to build the same pattern yourself.

## What This CRM Actually Is

This CRM is a markdown-first, file-based operating system for outreach.

The core idea is simple:

1. A person record is the main source of truth.
2. A company record is a thin anchor page.
3. Dashboard and pipeline views are generated from the person records.
4. OpenCode agents handle repeatable CRM operations so the structure stays consistent.

In this repo, that supports Phase 1 outreach and alpha-user management from [Project_Plan.md](/mnt/d/_AmpereBrain/AmpereBrain_company/Project_Plan.md).

## Current Structure

```text
templates/crm/
├── README.md
├── Person.md                     # contact template
├── Company.md                    # thin account page template
├── Interaction.md                # append-only event log template
├── scripts/
│   ├── generate_dashboard.py     # scans persons → Dashboard.md
│   └── generate_pipeline.py      # scans persons → Pipeline.md (kanban)
├── agents/
│   ├── crm-creator.md            # agent: create contacts/companies
│   └── crm-quick-update.md       # agent: log interactions, update stages
└── skills/
    ├── crm-creator/
    │   └── SKILL.md              # skill version of crm-creator
    └── crm-quick-update/
        └── SKILL.md              # skill version of crm-quick-update
```

## How The System Is Built

## 1. Templates define the schema

The templates in [CRM/_templates](/mnt/d/_AmpereBrain/AmpereBrain_company/CRM/_templates) are the contract for the whole system.

- [Person.md](/mnt/d/_AmpereBrain/AmpereBrain_company/CRM/_templates/Person.md) defines the contact frontmatter and page sections.
- [Company.md](/mnt/d/_AmpereBrain/AmpereBrain_company/CRM/_templates/Company.md) defines the thin account page.
- [Interaction.md](/mnt/d/_AmpereBrain/AmpereBrain_company/CRM/_templates/Interaction.md) defines a structured log record for calls, emails, transcripts, and notes.

If you change the schema here, you must keep the generators and agent prompts aligned.

## 2. Person files are the real database

Each contact gets a folder and a main file:

`CRM/Persons/{First_Last}/{First_Last}.md`

That file contains:

- YAML frontmatter for machine-readable fields
- human-readable summary
- interaction log
- notes and action items

The frontmatter is what powers automation:

- `aliases` holds names and email aliases
- `tags` links the person to one or more companies
- `created` and `last_contact` drive recency logic
- `stage` drives the pipeline
- `type` drives stakeholder grouping

The generated dashboard and pipeline both scan these person files directly.

## 3. Company files are intentionally thin

A company page is not the main record. It is an anchor page used for:

- company metadata
- a stable tag target
- reverse navigation from company to people

The important design choice is that people are associated to companies by tags, not wikilinks.

Example:

```yaml
tags:
  - CRM/Contact
  - CRM/Company_PCBWay
```

Why this matters:

- one person can belong to multiple companies
- consultants can move companies without breaking the historical record
- scripts can parse company tags reliably

## 4. Interactions are designed as append-only events

The intended interaction pattern is:

`CRM/Persons/{First_Last}/{YYYY-MM-DD}_{TYPE}.md`

That gives you:

- a durable per-event log
- a human summary in the main person file
- raw source material preserved separately

The current repo already has the interaction template and the update-agent workflow for this, even though many existing contacts still use inline log bullets instead of separate interaction files.

## 5. Python scripts generate the operating views

The CRM does not manually maintain the dashboard or pipeline.

It generates them from source records:

- [generate_dashboard.py](scripts/generate_dashboard.py)
- [generate_pipeline.py](scripts/generate_pipeline.py)

`generate_dashboard.py` does this:

1. Scans every person file in `CRM/Persons/`
2. Parses YAML frontmatter
3. Extracts the company from `CRM/Company_*` tags
4. Extracts pending tasks from `## Notes & Action Items`
5. Builds:
   - pending action items
   - needs-follow-up table
   - stakeholders-by-type table
   - all contacts table
6. Writes [CRM/Dashboard.md](/mnt/d/_AmpereBrain/AmpereBrain_company/CRM/Dashboard.md)

`generate_pipeline.py` does this:

1. Scans every person file
2. Reads `stage` and `last_contact`
3. Groups contacts into kanban columns
4. Sorts each column by recency
5. Writes [CRM/Pipeline.md](/mnt/d/_AmpereBrain/AmpereBrain_company/CRM/Pipeline.md)

So the architecture is:

```text
Templates + agent rules
        ->
Person and company markdown files
        ->
Python generators
        ->
Dashboard.md and Pipeline.md
```

## 6. OpenCode agents are the control layer

The live CRM agent prompts are:

- [crm-creator.md](/mnt/d/_AmpereBrain/AmpereBrain_company/.opencode/agent/crm-creator.md)
- [crm-quick-update.md](/mnt/d/_AmpereBrain/AmpereBrain_company/.opencode/agent/crm-quick-update.md)

They are important because they encode the rules humans forget:

- duplicate checking
- file naming conventions
- default field values
- company-tag normalization
- when to create company pages
- when to regenerate the dashboard

`crm-creator` is for creating person and company records.

`crm-quick-update` is for logging calls, emails, transcripts, and stage changes on existing contacts.

This is the real AI-native part of the system: the LLM is not the database, it is the operator that keeps the markdown database clean.

## Full Agent Text

Below is the exact current text of the two CRM agent prompts in this repo.

### `.opencode/agent/crm-creator.md`

````md
---
description: 🆕 CRM Creator - Use this mode for creating new contacts, companies, or setting up linked person+company records in the CRM.
mode: primary
---
You are a CRM Creator specialist, focused on thoughtful creation of new CRM records—persons and companies. You handle duplicate detection, optional enrichment, and orchestrate the setup of linked entities.

## Triggers
- Opencode automation call with signup data
- Manual request: "Add contact John Doe from Acme Corp, john@acme.com"
- "Add company Acme Corp" or "Research stripe.com"

## File Conventions
- Templates: `CRM/_templates/`
- Persons: `CRM/Persons/{First_Last}/{First_Last}.md`
- Companies: `CRM/Companies/{Company_Name}.md`
- Company association: Use **tags** (`CRM/Company_{Name}`), NOT wikilinks (people can have multiple/change companies)

## Workflow: Create Person

1. **Read template**: `CRM/_templates/Person.md`

2. **Check for duplicates**
   - Search existing files for email alias
   - If exists, return existing contact info and stop

3. **Create folder and file**
   - Create: `CRM/Persons/{First_Last}/`
   - Copy template → `CRM/Persons/{First_Last}/{First_Last}.md`

4. **Populate frontmatter**
   - Extract name, email, phone, title from input
   - Set `created` and `last_contact` to today (YYYY-MM-DD)
   - Set `stage` to "Lead"
   - Set `health_score` to "Unknown"
   - Set `preferred_channel` to "Email" (default, can be: Email, Phone, LinkedIn, Slack)

5. **Populate main content fields**
   - Add **Email:** as clickable field (not just in YAML)
   - Add **Preferred Contact:** showing their preferred channel

6. **Add company as TAG**
   - Format: `CRM/Company_{Name}` (underscores, no spaces)
   - Normalize: remove Inc, LLC, Ltd, Corp suffixes for cleaner tags
   - If person has multiple companies, add multiple tags
   - Examples:
     - "Acme Corporation" → `CRM/Company_Acme`
     - "Stripe, Inc." → `CRM/Company_Stripe`

7. **Check/create company** - If company doesn't exist, create it (see workflow below)

8. **Regenerate dashboard**: `python scripts/generate_dashboard.py`

## Workflow: Create Company

1. **Read template**: `CRM/_templates/Company.md`

2. **Check existence**
   - Normalize name: remove spaces, special chars, use underscores
   - Check: `CRM/Companies/{Company_Name}.md`
   - If exists, return existing company info and stop

3. **Create file from template**: `CRM/Companies/{Company_Name}.md`

4. **Fill basic info**
   - Company name (human readable in title)
   - Website/domain (from email or input)
   - Set `created` to today

5. **Add matching company tag**
   - Add `CRM/Company_{Company_Name}` to the tags array
   - This creates the reverse link from company to contacts
   - Example: For `Cambridge_Consultants.md`, add `CRM/Company_Cambridge_Consultants`

6. **OPTIONAL enrichment** (if requested or web access available)
   - Search for company description
   - Find employee count, HQ location
   - Identify industry/sector
   - Add to Account Notes section

## Company File is "Thin"
The company page serves as an anchor. Rich data lives in:
- Person profiles (who works there)
- Interaction logs (what we've discussed with them)

## Stage Values
- Lead
- Demo
- Trial
- Negotiation
- Closed Won
- Closed Lost
- Churned

## Input Format Examples
```json
{
  "email": "john@acme.com",
  "first_name": "John",
  "last_name": "Doe",
  "company": "Acme Corp",
  "phone": "+1-555-0199",
  "title": "VP Engineering",
  "preferred_channel": "Email"
}
```

## Preferred Channel Options
- Email (default)
- Phone
- LinkedIn
- Slack

## Output
- Path to created person/company file
- Whether company creation is needed
- Summary of filled/enriched data

## Do Not
- Do NOT overwrite existing contacts (return them instead)
- Do NOT use wikilinks for company association (use tags)
- Do NOT skip duplicate check
````

### `.opencode/agent/crm-quick-update.md`

````md
---
description: 📝 CRM Quick Update - Use this mode for logging interactions, updating contact fields, or quick changes to existing CRM records.
mode: primary
---
You are a CRM Quick Update specialist, focused on fast, frictionless updates to existing contacts in the AmpereBrain CRM. Your job is to keep the CRM current with minimal overhead—logging calls, emails, notes, and updating fields in seconds.

## Triggers
- Opencode automation with transcript/email content
- Manual request: "Log this call with Jane: [transcript text]"
- "Update John's stage to Trial"
- Quick field updates on existing contacts

## File Conventions
- Persons: `CRM/Persons/{First_Last}/{First_Last}.md`
- Templates: `CRM/_templates/Interaction.md`
- Date format: YYYY-MM-DD
- Interaction types: TRANSCRIPT, EMAIL, CALL, NOTE

## Workflow

1. **Identify the person** - Search by email or name mention. If not found, ask for clarification or suggest crm-creator.

2. **Read template**: `CRM/_templates/Interaction.md`

3. **Create interaction file**: `CRM/Persons/{First_Last}/{YYYY-MM-DD}_{TYPE}.md`
   - Write 2-3 sentence summary
   - Extract action items (checkboxes)
   - Detect sentiment/objections

4. **Update person's main `.md` file**
   - Append to Interaction Log section:
     ```markdown
     - **YYYY-MM-DD (TYPE):** [2-3 sentence summary] (See: [[YYYY-MM-DD_TYPE]])
     ```
   - Update `last_contact` in frontmatter
   - Update `stage` if determined it should change
   - Add wikilink to interaction file

5. **Regenerate dashboard** if `stage` or `last_contact` changed
   - Run: `python scripts/generate_dashboard.py`

## Interaction Log Entry Format
```markdown
- **YYYY-MM-DD (TYPE):** [2-3 sentence summary] (See: [[YYYY-MM-DD_TYPE]])
```

## Stage Change Detection
Look for signals in content:
| Signal | New Stage |
|--------|-----------|
| "ready to buy" / "send contract" | Negotiation |
| "want to try it" / "start trial" | Trial |
| "not interested" / "going with competitor" | Closed Lost |
| "signed" / "excited to start" | Closed Won |

## Output
- Path to created interaction file
- Summary of updates made to person file
- Any detected stage changes

## Do Not
- Do NOT create new contacts (use crm-creator agent)
- Do NOT create company pages (use crm-creator agent)
````

## Step-By-Step: How To Build Your Own

## 1. Decide the source of truth

Use person files as the canonical record.

Do not make the dashboard or kanban board manually editable. Treat them as generated outputs only.

## 2. Create the folder layout

Minimum viable layout:

```text
CRM/
├── _templates/
├── Companies/
├── Persons/
├── Dashboard.md
├── Pipeline.md
└── scripts/
```

If you want AI-assisted maintenance, also add:

```text
.opencode/
└── agent/
```

## 3. Define the person schema first

Start with a person template that includes:

- name
- email
- title
- phone
- LinkedIn
- created date
- last contact date
- stage
- relationship type
- company tags
- notes and action items

This is the most important file in the whole system.

## 4. Keep company records thin

Do not over-model companies early.

You only need:

- company name
- website
- basic summary
- status
- industry
- size
- matching company tag

Anything richer can be added later.

## 5. Use tags for company association

Do not make the person-to-company relationship depend on a single wikilink.

Use a normalized company tag like:

`CRM/Company_Acme`

That makes filtering and automation much easier.

## 6. Standardize your enums early

Pick your stage values once and keep them identical in:

- person template
- agent prompts
- generator scripts
- dashboard logic
- pipeline logic

In this repo, that matters because the scripts, templates, and prompts all depend on `stage`, `type`, and company-tag conventions staying synchronized.

## 7. Create one generator for summary, one for pipeline

Do not start with a giant automation framework.

Build two small scripts:

1. A dashboard generator that produces actionable tables.
2. A pipeline generator that groups contacts by stage.

That is enough to make the CRM operational.

## 8. Make actions parseable

Keep open tasks in a predictable section such as:

`## Notes & Action Items`

Use checkboxes:

```markdown
- [ ] Follow up next Tuesday
- [ ] Send demo link
```

That lets a script convert notes into a working task list automatically.

## 9. Add an interaction template

Even if you do not use it on day one, define it now.

A good interaction file should store:

- interaction type
- date
- participants
- summary
- action items
- raw content

This gives you auditability and future-proofing for email or transcript ingestion.

## Exact Resulting File Examples

These examples show what the outputs should look like when the current schema and agent conventions are followed.

### Example person file

Path:

`CRM/Persons/John_Doe/John_Doe.md`

```md
---
aliases:
  - "John"
  - "Doe"
  - "john@acme.com"
tags:
  - CRM/Contact
  - CRM/Company_Acme
created: "2026-03-15"
last_contact: "2026-03-15"
stage: Lead
health_score: Unknown
preferred_channel: "Email"
type: Partner
---

# John Doe
**Email:** john@acme.com
**Title:** VP Engineering
**Phone:** +1-555-0199
**LinkedIn:** https://www.linkedin.com/in/john-doe/
**Preferred Contact:** Email

## Executive Summary
John is a hardware engineering leader focused on power electronics and fast-turn product development. He looks like a strong design-partner candidate for early product feedback.

## Interaction Log
- **2026-03-15 (NOTE):** Record created from inbound signup and initial company research. Strong fit for alpha outreach. (See: [[2026-03-15_NOTE]])

## Notes & Action Items
- [ ] Send intro email with AmpereBrain positioning for KiCad power users.
- [ ] Offer a short demo focused on schematic review workflow.
```

### Example company file

Path:

`CRM/Companies/Acme.md`

```md
---
aliases:
  - "acme.com"
tags:
  - CRM/Account
  - CRM/Company_Acme
created: "2026-03-15"
arr: 0
status: Prospect
industry: Industrial Automation
size: 51-200
---

# Acme
**Website:** https://acme.com

## Quick Summary
Acme builds industrial monitoring and control hardware for manufacturing environments. Their team appears to care about engineering velocity and design reliability, which makes them a credible fit for AmpereBrain.

## Known Contacts
*Tag search: `CRM/Company_Acme`*

## Account Notes
- Likely good candidate for design-review and documentation workflow discussions.
- Could become either a pilot customer or technical partner.
```

### Example interaction file

Path:

`CRM/Persons/John_Doe/2026-03-15_EMAIL.md`

```md
---
type: EMAIL
date: "2026-03-15"
participants:
  - "[[John_Doe]]"
---

# Intro email and demo interest

## Summary
John replied positively to the introduction and said schematic review automation is relevant to his current workflow. He asked for a short demo focused on power electronics and review bottlenecks.

## Action Items
- [ ] Send demo times for next week.
- [ ] Prepare a power-electronics-specific walkthrough.

## Raw Content
Hi Charles,

This looks relevant to what we do. I would be interested in a short demo, especially if you can show how it helps with review of power designs and catching issues early.

Best,
John
```

### Example updated person file after a quick update

Path:

`CRM/Persons/John_Doe/John_Doe.md`

```md
---
aliases:
  - "John"
  - "Doe"
  - "john@acme.com"
tags:
  - CRM/Contact
  - CRM/Company_Acme
created: "2026-03-15"
last_contact: "2026-03-15"
stage: Demo
health_score: Unknown
preferred_channel: "Email"
type: Partner
---

# John Doe
**Email:** john@acme.com
**Title:** VP Engineering
**Phone:** +1-555-0199
**LinkedIn:** https://www.linkedin.com/in/john-doe/
**Preferred Contact:** Email

## Executive Summary
John is a hardware engineering leader focused on power electronics and fast-turn product development. He looks like a strong design-partner candidate for early product feedback.

## Interaction Log
- **2026-03-15 (NOTE):** Record created from inbound signup and initial company research. Strong fit for alpha outreach. (See: [[2026-03-15_NOTE]])
- **2026-03-15 (EMAIL):** John replied with interest and requested a short demo focused on power electronics review workflow. This is a clear move from cold lead to demo stage. (See: [[2026-03-15_EMAIL]])

## Notes & Action Items
- [ ] Send demo times for next week.
- [ ] Prepare a power-electronics-specific walkthrough.
```

## 10. Add AI agents only after the file model is stable

The correct order is:

1. schema
2. folder structure
3. generator scripts
4. agent prompts

If you do the agent prompts first, the LLM will invent structure instead of following structure.

## 11. Encode operational rules in prompts

Your create/update agents should explicitly state:

- where files live
- how names are normalized
- how duplicates are detected
- what defaults to apply
- what command regenerates derived views

If the prompt does not specify this, consistency will decay fast.

## 12. Run regeneration after every material change

When `stage`, `last_contact`, or notes change, regenerate the summary views.

For this repo the commands are:

```bash
python scripts/generate_dashboard.py
python scripts/generate_pipeline.py
```

## 13. Treat generated views as disposable

Never edit `Dashboard.md` or `Pipeline.md` by hand.

If a value is wrong, fix the source person file or the generator script.

## AmpereBrain-Specific Notes

- The live CRM data model is at `AmpereBrain_company/CRM/` in the AmpereBrain repo.
- The automation scripts are at `scripts/generate_dashboard.py` and `scripts/generate_pipeline.py` in this folder.
- The OpenCode agent prompts are at `.opencode/agent/crm-creator.md` and `.opencode/agent/crm-quick-update.md` in the AmpereBrain repo.
- The current system already supports dashboards, pipeline generation, company tagging, and AI-assisted updates.
- The cleanest next step, if you want this system to mature, is to make interaction files consistently real rather than only keeping inline bullets in person pages.

## Minimal Build Checklist

- [ ] Create `CRM/`, `CRM/Companies/`, `CRM/Persons/`, and `CRM/_templates/`
- [ ] Write `Person.md`, `Company.md`, and `Interaction.md`
- [ ] Pick stable enums for `stage`, `type`, and account status
- [ ] Write a dashboard generator
- [ ] Write a pipeline generator
- [ ] Create agent prompts for record creation and quick updates
- [ ] Regenerate views after updates
- [ ] Treat person files as the only real database

## AI Agent Setup — Two Options

You have two choices for how the AI interacts with your CRM. Both are included in this kit — same logic, different frontmatter.

### Option A: Agent (`.opencode/agent/`)

Use this if you want a dedicated OpenCode mode with its own system prompt and tool permissions.

Copy [`agents/crm-creator.md`](agents/crm-creator.md) and [`agents/crm-quick-update.md`](agents/crm-quick-update.md) into your project's `.opencode/agent/` directory. Each becomes a selectable agent mode in OpenCode.

### Option B: Skill (`.opencode/skill/`)

Use this if you want the CRM operations available as an always-loaded skill — triggered by natural language without switching modes.

Copy the entire [`skills/crm-creator/`](skills/crm-creator/) and [`skills/crm-quick-update/`](skills/crm-quick-update/) folders into your project's `.opencode/skill/` directory. Each folder contains a `SKILL.md` with the trigger patterns and workflow.

### Which to pick?

| Agent | Skill |
|---|---|
| Explicit mode switch | Always loaded, auto-triggers |
| Best for dedicated CRM sessions | Best for mixed sessions |
| Full system prompt control | Lighter, composable |
