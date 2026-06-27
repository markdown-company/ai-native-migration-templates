# AI-Native Migration Plan — Template

Use this template to build your own company migration plan. Copy it in your new folder where the migration will happen, give access to an AI to your whole company folder, then get it to write the plan. Then, and it's critical: open a new conversation and request to review the plan. Several times.

---

## Purpose

Define how to reorganize `[Company Name]` files into an AI-ready, access-aware folder system.

Goal: make company knowledge easier to search, summarize, link, review, and use with AI tools — while keeping responsibilities and access boundaries clear.

## Business Context

- **Current Date:** `[YYYY-MM]`
- **Primary Product/Focus:** `[Product Name]`
- **Legacy Products:** `[Legacy Product Names]`

## Current State Assessment

| Metric | Value |
|--------|-------|
| Total files | `[N]` |
| Total size | `[N GB]` |
| Documents (PDF, DOCX, etc.) | `[N]` |
| Eras/periods | `[e.g., legacy + active]` |

## Core Decisions

1. Migrate into a new root folder first.
2. Current folder tree remains untouched during migration.
3. Files are copied first, not moved.
4. Old folder tree deleted only after validation and explicit approval.
5. Keep existing sync system (Nextcloud, SharePoint, etc.) initially.
6. Git for markdown notes, dashboards, migration logs, mappings — not for full binary backup.
7. Folder names: plain ASCII, no emoji.
8. Use access-aware vaults, not one giant vault.
9. Functional areas get a `Company/` subfolder (general) + product subfolders (product-specific).
10. Legal vault: only contracts, signed docs, NDAs, corporate legal, legal filings.
11. Privacy policies are product documents, not legal vault documents.
12. No separate finance vault — budgets stay in product/investor/grant context.
13. Handovers not treated as GDPR-sensitive by default.
14. Backlinks > metadata for most notes.
15. Frontmatter optional — use only where dashboards/filtering needs it.
16. Exact duplicate removal only — no auto-deletion of near-duplicates or versions.
17. OCR is later-stage enrichment, not first migration phase.

## Target Root Structure

```
[Company Name] Reorganization/
+-- 00-Migration Control/
+-- 01-Main Vault/
+-- 02-Legal Vault/
+-- 03-HR and GDPR Vault/
```

After validation and approval, rename to the final company vault name.

## Access Model

### 01-Main Vault
Operational company knowledge: Products, Relationships, Investors, Marketing, Research, Market Research, Operations.

### 02-Legal Vault
Signed, contractual, corporate-legal, formal filings, legally binding documents.

### 03-HR and GDPR Vault
HR-related and personal-data-sensitive material requiring restricted access.

## Target Folder Tree

```
[Company Name] Reorganization/
+-- 00-Migration Control/
|   +-- AI Migration Plan.md
|   +-- Folder Mapping.md
|   +-- Validation Checklist.md
|   +-- README.md
|   +-- convert                    (unified CLI)
|   +-- convert_docx_to_md.py
|   +-- convert_xls_to_md.py
|   +-- pyproject.toml
|   +-- .venv/
|   +-- Duplicate Reports/
|   +-- Migration Logs/
|
+-- 01-Main Vault/
|   +-- 01-Products/
|   |   +-- [Product A]/
|   |   |   +-- Product Notes/
|   |   |   +-- App/
|   |   |   +-- Launch/
|   |   |   +-- Feedback/
|   |   |   +-- Privacy Policy/
|   |   |   +-- Assets/
|   |   |   +-- Budgets and Planning/
|   |   |   +-- [Product A] Dashboard.md
|   |   |
|   |   +-- [Product B]/
|   |       +-- Product Notes/
|   |       +-- [Component]/
|   |       +-- [App Legacy]/
|   |       +-- Testing/
|   |       +-- Research Links/
|   |       +-- Budgets and Planning/
|   |       +-- [Product B] Dashboard.md
|   |
|   +-- 02-Relationships/
|   |   +-- Companies/
|   |   +-- Individuals/
|   |   +-- Interactions/
|   |   +-- Pipelines/
|   |   +-- Relationship Files/
|   |   +-- Relationships Dashboard.md
|   |
|   +-- 03-Investors/
|   |   +-- Investor Companies/
|   |   +-- Investor Individuals/
|   |   +-- Interactions/
|   |   +-- Pipeline/
|   |   +-- Pitch Materials/
|   |   +-- Data Room Draft/
|   |   +-- Budgets and Financial Planning/
|   |   +-- Investor Dashboard.md
|   |
|   +-- 04-Marketing/
|   |   +-- Company/
|   |   |   +-- Brand/
|   |   |   +-- Website/
|   |   |   +-- Books_and_Booklets/
|   |   |   +-- Social Media/
|   |   |   +-- Photos_and_Videos/
|   |   |   +-- Flyers/
|   |   |   +-- Rollup_Design/
|   |   +-- [Product A]/
|   |   |   +-- Launch/
|   |   |   +-- Brand/
|   |   |   +-- Social Media/
|   |   |   +-- Photos_and_Videos/
|   |   |   +-- App_Preview/
|   |   |   +-- Testimonials/
|   |   |   +-- Website/
|   |   +-- [Product B]/
|   |       +-- Brand/
|   |       +-- Social Media/
|   |       +-- Photos_and_Videos/
|   |   +-- Marketing Dashboard.md
|   |
|   +-- 05-Research/
|   |   +-- Company/
|   |   |   +-- Scientific Papers/
|   |   |   +-- Technical Research/
|   |   +-- [Product A]/
|   |   |   +-- Scientific Papers/
|   |   |   +-- Technical Research/
|   |   +-- [Product B]/
|   |       +-- [Studies]/
|   |       +-- Scientific Papers/
|   |       +-- Technical Research/
|   |   +-- Research Dashboard.md
|   |
|   +-- 06-Market Research/
|   |   +-- Company/
|   |   |   +-- Competition Analysis/
|   |   |   +-- Market Information/
|   |   |   +-- Business Use Cases/
|   |   |   +-- Industry Notes/
|   |   +-- [Product A]/
|   |   |   +-- Competition Analysis/
|   |   |   +-- Market Information/
|   |   +-- [Product B]/
|   |       +-- Competition Analysis/
|   |       +-- Market Information/
|   |   +-- Market Research Dashboard.md
|   |
|   +-- 07-Operations/
|   |   +-- Company/
|   |   |   +-- SOPs/
|   |   |   +-- Templates/
|   |   |   +-- Meeting Notes/
|   |   |   +-- Process Documentation/
|   |   |   +-- Team Handovers/
|   |   +-- [Product A]/
|   |   |   +-- SOPs/
|   |   |   +-- Process Documentation/
|   |   |   +-- Meeting Notes/
|   |   +-- [Product B]/
|   |       +-- SOPs/
|   |       +-- Process Documentation/
|   |       +-- Meeting Notes/
|   |   +-- Operations Dashboard.md
|   |
|   +-- Main Vault Dashboard.md
|
+-- 02-Legal Vault/
|   +-- Contracts/
|   +-- Signed Agreements/
|   +-- IP_and_Patent_Filings/
|   +-- NDAs/
|   +-- Corporate/
|   +-- Legal Templates/
|   +-- Legal Dashboard.md
|
+-- 03-HR and GDPR Vault/
    +-- Employment Documents/
    +-- CVs/
    +-- Hiring/
    +-- Team Records/
    +-- HR Personal Data/
    +-- GDPR/
    +-- HR and GDPR Dashboard.md
```

## Folder Responsibilities

### 00-Migration Control
Purpose: manage migration itself. Outside operational vaults. Holds planning docs, mapping, validation, duplicate reports, logs, and document conversion tools.

### 01-Main Vault/01-Products
Product-specific knowledge: notes, app material, launch, feedback, privacy policies, testing, assets, budgets.

### 01-Main Vault/02-Relationships
CRM-ready relationship management for companies and individuals. Active, inactive, and historical — all stay here.

### 01-Main Vault/03-Investors
Investor management with CRM-like structure. Separate from general relationships because investor workflows need their own context.

### 01-Main Vault/04-Marketing
Marketing and public-facing assets. Organized by audience: `Company/` for general, `[Product]/` for product-specific.

### 01-Main Vault/05-Research
Scientific and technical research. Separate from market research, operations, SOPs, and meeting notes.

### 01-Main Vault/06-Market Research
Business and market understanding: competition, market info, use cases, industry notes.

### 01-Main Vault/07-Operations
Operational knowledge: SOPs, templates, meeting notes, process docs, team handovers.

### 02-Legal Vault
Legal and signed material: contracts, signed agreements, NDAs, corporate docs, IP/patent filings.

### 03-HR and GDPR Vault
HR and personal-data-sensitive material: employment, hiring, CVs, team records, GDPR.

## Exclusions and Manual Review

Rules:
1. Do not copy known confidential external-store documents into the new vault unless explicitly in scope.
2. Mark unclear folders for manual review.
3. Use mapping statuses: `copy`, `reference`, `manual review`, `exclude`.
4. Track exclusions in migration control.
5. When in doubt, don't copy into a broader-access vault.

## .gitignore for Search Efficiency

Add a `.gitignore` in the migration repository root to keep `grep` / `rg` focused on text files. Without it, every search scans thousands of binary files — slow and noisy.

```gitignore
# Archives and old folders
_Archive - DO NOT EDIT/
OLD*/
ARCHIVE*/

# Editor / OS
.obsidian/
.trash/
.DS_Store
Thumbs.db

# Dependencies (matches any depth)
node_modules/

```

This is especially important for a 5,000+ file company vault. ripgrep skips binary files by default, so the exclude list should focus on non-binary noise: `node_modules/`, `_Archive/`, `OLD*/`, `.git/` — and any other generated folders that don't belong in the vault.

## Folder Mapping

Create a mapping table before copying. Example structure:

| Current Folder/File | Destination | Action | Notes |
|---|---|---|---|
| `[Source Path]` | `01-Main Vault/[...]` | copy / convert / reference / manual review | `[Context]` |

The mapping should distinguish `copy`, `reference`, `manual review`, and `exclude`.

## Relationship Model for CRM (optional)

Lightweight markdown CRM. Each important company and individual gets one `.md` note with backlinks. Recommended for Stakeholder management.

### Company Note
```markdown
# [Company Name]

Status: [Active / Historical / Inactive]
Type: [Customer / Partner / Investor / Vendor / Other]

## Summary

## People

- [[Person Name]]

## Relationship History

## Related Products

- [[Product A]]
- [[Product B]]

## Interactions

- [[YYYY-MM-DD - Company - Meeting Notes]]

## Related Files

## Open Questions
```

### Individual Note
```markdown
# Person Name

Company: [[Company Name]]
Role:
Status:

## Summary

## Relationship

## Interactions

## Related Products

## Related Files

## Open Questions
```

## Investor Model (optional)

### Investor Company Note
```markdown
---
type: investor-company
status:
stage:
last_contact:
next_action:
owner:
---

# Investor Company Name

## Summary

## Investment Fit

## People

- [[Investor Person Name]]

## Interaction History

## Open Actions

## Related Files
```

### Investor Individual Note
```markdown
---
type: investor-person
company:
status:
last_contact:
next_action:
owner:
---

# Investor Person Name

Company: [[Investor Company Name]]

## Summary

## Relationship

## Interactions

## Open Actions

## Related Files
```

## Markdown and Metadata Policy (customize)

1. Use backlinks as default connection method.
2. No frontmatter on every note by default.
3. Frontmatter only for dashboards, filtering, structured tracking.
4. Product notes, meeting notes, handovers, SOPs → plain markdown.
5. Pipeline, investor, high-priority relationship records → light frontmatter.

## Naming Convention

Date-first where chronology matters:

```
YYYY-MM-DD - Subject
```

Rules:
1. Don't rename every file or folder unnecessarily. Only when the timeline makes sense. For example: Public Funding applications.

## Duplicate Handling

1. Run exact-duplicate detection (by hash) before/during migration.
2. Remove only obvious exact duplicates.
3. Do not auto-delete near-duplicates, drafts, or different versions.
4. Re-run detection after migration.
5. Keep duplicate report in `00-Migration Control/Duplicate Reports/`.

## Conversion Tools

Located in `00-Migration Control/`. Unified CLI:

```
./convert document.docx -o output.md
./convert document.doc -o output.md
./convert data.xls --summary -o output.md
./convert data.xlsx --sheet "Sheet1"
./convert feedback.xls --limit 10
./convert slides.pptx -o slides.md
```

Conversion rules:
- Structured data (leads, feedback, contacts) → convert to `.md` table/summary.
- Text documents (policies, handovers, notes) → convert to `.md`.
- Presentations (pitch decks) → convert to Marp `.md`.
- Complex spreadsheets (budgets, financial models) → keep `.xlsx`, optionally add summary `.md`.

## OCR Policy

OCR is later-stage enrichment. First phase: structure, access, relationships, backlinks, duplicates, conversion, validation.

## Sync and Versioning

- Existing sync system (Nextcloud/SharePoint/etc.) remains initial sync.
- Git: markdown notes, dashboards, mapping files, migration logs, validation checklists, templates.
- Git is not primary backup for large binary-heavy folder trees.

## Migration Safety Model

1. Create reorganization root folder.
2. Keep old folder tree untouched.
3. Copy files, never move.
4. Validate all files represented in new structure.
5. Review vault access boundaries.
6. Remove only exact duplicates (safe).
7. Delete old tree only after validation and explicit approval.
8. Rename reorganization root after final approval.

## Step-by-Step Migration Process

### Step 1: Create Reorganization Root

### Step 2: Create Migration Control Folder (outside operational vaults)

### Step 3: Create Draft Folder Mapping

### Step 4: Create Vault Folders

### Step 5: Copy Files Into New Structure

Copy by responsibility, not original location. Convert binary documents to Markdown using `./convert`.

### Step 6: Create Relationship Notes

One `.md` per important company and individual. Inactive/historical stay in Relationships with status marked.

### Step 7: Create Investor Notes

Investor company and individual notes in `03-Investors/`. Light metadata where useful.

### Step 8: Add Backlinks

Connect companies, individuals, investors, products, meetings, launch, feedback, contracts, research, decisions.

### Step 9: Handle Exact Duplicates

Detect and remove only exact duplicates.

### Step 10: Validate Completeness

- Original vs. reorganized file count.
- Duplicate report.
- Manual review of skipped/unclear files.
- Manual-destination files reviewed.

### Step 11: Review Access Boundaries

- Signed docs → Legal Vault?
- Privacy policies → product folders?
- Investor files → Investors?
- HR/private → HR and GDPR Vault?
- Handovers placed by content, not auto-treated as sensitive?
- Budgets in context (product/investor/grant)?

### Step 12: Approve Final Structure

### Step 13: Delete Old Folder Tree

### Step 14: Rename Reorganization Root

## Validation Checklist

- [ ] New root folder created.
- [ ] Migration control folder created outside operational vaults.
- [ ] Main Vault created.
- [ ] Legal Vault created.
- [ ] HR and GDPR Vault created.
- [ ] Folder mapping reviewed before copying.
- [ ] Files copied, not moved.
- [ ] Product material copied (converted from binary where appropriate).
- [ ] Privacy policies placed under product.
- [ ] Feedback copied to product feedback.
- [ ] Client/partner data converted to relationships pipeline.
- [ ] Legacy product files copied.
- [ ] Legal/signed documents in Legal Vault.
- [ ] HR/private data in HR and GDPR Vault.
- [ ] Investors in Investor section.
- [ ] Research separated from market research.
- [ ] SOPs/operations separated from research.
- [ ] Historical relationships kept with status marked.
- [ ] Exact duplicate report generated.
- [ ] Exact duplicates removed only where safe.
- [ ] No near-duplicates or versions deleted automatically.
- [ ] Completeness validation run.
- [ ] Missing-file report reviewed.
- [ ] Excluded/reference-only files accounted for.
- [ ] Access boundaries reviewed.
- [ ] Final approval received.
- [ ] Old folder tree deleted after approval.
- [ ] Reorganization root renamed after approval.

## Open Questions (just examples, replace with own)

1. What should the final vault name be?
2. Which folders contain confidential documents stored elsewhere (exclude)?
3. Which relationship records first: customers, partners, vendors, all major?
4. Which investor records prioritized first?
5. Budget files: copy as-is, summarize to markdown, or both?
6. Which documents need manual review before placement?
7. Which dashboards matter most: product, relationships, investors, or migration validation?
