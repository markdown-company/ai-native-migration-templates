---
# letter.md — sample Markdown letter rendered through company-theme.tex
#
# Build it:
#     just pdf letter.md
# or raw Pandoc:
#     pandoc letter.md -o letter.pdf \
#       --pdf-engine=xelatex --template=company-theme.tex
#
# Every variable below flows into the LaTeX template ($company$, $sender$,
# $recipient$, etc.). Edit the values; keep the keys. Add or drop keys to
# match whatever your company-theme.tex expects.

template: company-theme
documenttype: letter

# --- WHO / WHEN (edit these) -----------------------------------------
company: "Acme"                 # appears in header / letterhead
sender: "Jordan Reyes"          # signatory name
sender-title: "Head of Partnerships"
recipient: "Ms. Dana Liu"
recipient-org: "Liu & Associates"
date: "2026-06-24"
subject: "Proposal: Q3 engagement"

# --- CONTACT BLOCK (optional — remove to hide) -----------------------
sender-address: "120 Market St, Suite 400, San Francisco, CA 94105"
sender-email: "jordan@acme.example"
---

Dear Ms. Liu,

Thank you for the call last week. This letter confirms the scope, timeline, and pricing for the Q3 engagement we discussed.

## Scope of Work

We will migrate your team's knowledge base and CRM into a plain-text vault and stand up the AI-assisted reporting pipeline. Specifically:

- **Week 1–2:** Audit current tooling, map folders, write the migration plan.
- **Week 3:** Convert the Office archive to Markdown; validate nothing is lost.
- **Week 4:** Brand the templates (letters, reports, decks) and hand over.

## Investment

The fixed fee for the engagement is **$24,000**, billed in two halves: on signing, and on delivery. Expenses are included.

## Next Steps

If this reflects our conversation, sign and return the attached copy and we'll hold the July start date. Happy to jump on a call if anything needs sharpening.

Warm regards,

Jordan Reyes
Head of Partnerships, Acme
