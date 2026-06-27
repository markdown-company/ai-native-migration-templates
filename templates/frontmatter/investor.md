# Investor Frontmatter Schemas

Two schemas for tracking investors CRM-style. Copy the one you need.

The frontmatter powers the pipeline view; the body holds the prose. Keep
both schemas consistent *within* the investor relationship — don't export
these fields to unrelated notes.

---

## Investor Company Note

Use one note per investor **firm**.

```markdown
---
type: investor-company
status:          # active / passed / engaged / closed — the pipeline state
stage:           # first-contact / diligence / term-sheet / funded — how far along
last_contact:    # YYYY-MM-DD — date of most recent interaction
next_action:     # one-line next step (e.g. "Send updated deck")
owner:           # person on your team who owns this relationship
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

---

## Investor Individual Note

Use one note per **person** at an investor firm.

```markdown
---
type: investor-person
company:         # [[Investor Company Name]] — backlink to the firm
status:          # active / passed / engaged / closed
last_contact:    # YYYY-MM-DD
next_action:     # one-line next step
owner:           # person on your team who owns this relationship
---

# Investor Person Name

Company: [[Investor Company Name]]

## Summary

## Relationship

## Interactions

## Open Actions

## Related Files
```

---

## Field Notes

- **Five frontmatter fields only.** These are the ones a dashboard sorts and filters by.
- Everything else (thesis, history, fit) stays in the body as prose and backlinks.
- `next_action` is a single line, not a list — if there's more than one, it's an "Open Actions" heading in the body.
- `last_contact` is a date; update it on every real interaction. This is the field that tells you when a lead is going cold.
