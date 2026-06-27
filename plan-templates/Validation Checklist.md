# Validation Checklist

- [ ] New root folder created.
- [ ] Migration control folder created outside operational vaults.
- [ ] Main Vault created.
- [ ] Legal Vault created.
- [ ] HR and GDPR Vault created.
- [ ] Folder mapping reviewed before copying.
- [ ] Files copied, not moved.
- [ ] Privacy policy placed under product.
- [ ] Legal/signed documents separated into Legal Vault.
- [ ] HR/private personal data separated into HR and GDPR Vault.
- [ ] Handovers placed by actual content, not treated as GDPR-sensitive by default.
- [ ] Investors separated into Investor section.
- [ ] Research separated from market research.
- [ ] SOPs and operations separated from research.
- [ ] Historical/inactive relationships kept in Relationships.
- [ ] Exact duplicate report generated.
- [ ] Exact duplicates removed only where safe.
- [ ] No near-duplicates or alternate versions deleted automatically.
- [ ] Completeness script run.
- [ ] Missing-file report reviewed.
- [ ] Excluded/reference-only files accounted for.
- [ ] Access boundaries reviewed.
- [ ] Final approval received.
- [ ] Old folder tree deleted after approval.
- [ ] Reorganization root renamed after approval.

## Validation Command

From the original `company/` folder, run:

```bash
python3 "[Company Name] Reorganization/00-Migration Control/check_migration_completeness.py"
```

Use faster filename/size mode for a rough check:

```bash
python3 "[Company Name] Reorganization/00-Migration Control/check_migration_completeness.py" --mode name-size
```

Use strict one-to-one copy validation:

```bash
python3 "[Company Name] Reorganization/00-Migration Control/check_migration_completeness.py" --require-counts
```
