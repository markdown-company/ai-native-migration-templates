# Project-Tag Frontmatter Schema

When files belong to one project, they share the same frontmatter tag
automatically. That's the whole schema.

---

## The Rule

Every file in a project folder gets one frontmatter line:

```yaml
---
project: acme-launch
---
```

The trigger is the **relationship** — these files belong to the same
effort — not the team, not the file type, not the file location.

---

## When to Use It

- A product launch (every note, meeting, and research doc shares `project: acme-launch`).
- A grant or funding round.
- Any effort where you want "show me everything for X" in one query.

---

## Example Project Note

```markdown
---
project: acme-launch
---

# Acme Launch — Kickoff

## Goal

## Timeline

## Related Files

- [[2026-06-24 - Acme Launch - Strategy Note]]
- [[2026-06-25 - Acme Launch - Meeting Notes]]
```

---

## Field Notes

- **One tag per project**, inherited by everything in the folder.
- **Don't add `owner`, `status`, or `priority` unless a board or dashboard will query them.** Keep it to the project tag until something demands more — then borrow from `investor.md` or `relationship.md`, don't invent a new schema.
- **Project tags are not uniform across the vault.** Each project defines its own tag, and they only need to be consistent *within* the project. Marketing's `project: spring-campaign` has nothing to do with Engineering's `project: api-v2`, and that's correct.
- **A file can belong to one project.** If you're tempted to stack `project: [a, b, c]`, you're probably looking at two relationships. Split the note.
