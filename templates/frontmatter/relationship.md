# Relationship Frontmatter Schemas

A lightweight Markdown CRM: one note per company, one note per individual.

These notes lean on **backlinks**, not frontmatter. The connection *is*
the graph — no YAML needed by default.

---

## Company Note

Use one note per **company** you have a relationship with.

```markdown
# Company Name

Status:          # active / historical / inactive — historical ≠ archived
Type:            # customer / partner / investor / vendor / other

## Summary

## People

- [[Person Name]]

## Relationship History

## Related Products

- [[Product Name]]

## Interactions

- [[YYYY-MM-DD - Company - Meeting Notes]]

## Related Files

## Open Questions
```

---

## Individual Note

Use one note per **person**.

```markdown
# Person Name

Company:         # [[Company Name]]
Role:
Status:          # active / historical / inactive

## Summary

## Relationship

## Interactions

## Related Products

## Related Files

## Open Questions
```

---

## Field Notes

- **No YAML by default.** `Status` and `Type` are plain-text lines in the body. Add frontmatter only if you build a relationship dashboard that queries a field.
- **Historical relationships stay in place.** An inactive customer is still a customer. Mark it `Status: Historical`, don't push it into an archive — the AI needs the past to reason about the present.
- **One note per entity.** Don't duplicate a company across folders. One canonical note; everything backlinks to it.
- **Interactions are backlinked, not pasted.** Meeting notes live as their own files; the relationship note links to them with `[[...]]`.
