#!/usr/bin/env python3
"""
CRM Dashboard Generator
Scans all person files and generates Dashboard.md with sorted tables.
"""

import os
import re
from datetime import datetime, timedelta
from pathlib import Path

try:
    import yaml
except ImportError:
    print("Installing PyYAML...")
    os.system("pip install pyyaml")
    import yaml


def parse_frontmatter(content: str) -> dict:
    """Extract YAML frontmatter from markdown content."""
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", content, re.DOTALL)
    if match:
        try:
            return yaml.safe_load(match.group(1))
        except yaml.YAMLError:
            return {}
    return {}


def get_company_from_tags(tags: list) -> tuple[str, str]:
    """Extract company name from tags with smart TLD detection.

    Returns:
        tuple: (encoded_name for file path, decoded_name for display)
        Example: ("Adamhott_io", "Adamhott.io")

    Handles domain-based company tags where underscores represent:
    - Dots in TLDs: Adamhott_io → Adamhott.io
    - Multi-part TLDs: Airgence_co_uk → Airgence.co.uk
    - Spaces in names: Cambridge_Consultants → Cambridge Consultants
    """
    if not tags:
        return ("", "")

    for tag in tags:
        if tag.startswith("CRM/Company_"):
            encoded = tag.replace("CRM/Company_", "")
            decoded = decode_company_name(encoded)
            return (encoded, decoded)
    return ("", "")


def decode_company_name(encoded_name: str) -> str:
    """Decode company name from tag-encoded format.

    Converts underscores back to appropriate characters:
    - TLD patterns (_io, _com, _ca, etc.) become dots
    - Multi-part TLDs (_co_uk, _co_nz, etc.) become dotted versions
    - Remaining underscores become spaces
    """
    # Multi-part TLDs (must check first, before single TLDs)
    multi_tlds = [
        "_co_uk",
        "_co_nz",
        "_co_za",
        "_co_in",
        "_co_jp",
        "_com_au",
        "_com_br",
        "_com_mx",
    ]
    for tld in multi_tlds:
        if encoded_name.endswith(tld):
            base = encoded_name[: -len(tld)]
            dotted_tld = tld.replace("_", ".")
            return format_base_name(base) + dotted_tld

    # Single TLDs
    single_tlds = [
        "_io",
        "_com",
        "_net",
        "_org",
        "_edu",
        "_gov",
        "_mil",
        "_ca",
        "_uk",
        "_de",
        "_it",
        "_fr",
        "_es",
        "_nl",
        "_pl",
        "_be",
        "_ch",
        "_at",
        "_au",
        "_nz",
        "_jp",
        "_cn",
        "_in",
        "_br",
        "_mx",
        "_za",
        "_ru",
        "_kr",
        "_tw",
        "_us",
        "_eu",
        "_tv",
        "_me",
        "_info",
        "_biz",
        "_tech",
        "_dev",
        "_app",
    ]
    for tld in single_tlds:
        if encoded_name.endswith(tld):
            base = encoded_name[: -len(tld)]
            dotted_tld = "." + tld[1:]  # Remove leading underscore, add dot
            return format_base_name(base) + dotted_tld

    # No TLD found - all underscores are spaces
    return encoded_name.replace("_", " ")


def format_base_name(base: str) -> str:
    """Format the base part of a company name (before TLD).

    Remaining underscores in the base become spaces.
    """
    if not base:
        return ""
    return base.replace("_", " ")


def get_persons(crm_root: Path) -> list[dict]:
    """Scan all person files and return list with metadata."""
    persons = []
    persons_dir = crm_root / "Persons"

    if not persons_dir.exists():
        return persons

    for person_folder in persons_dir.iterdir():
        if not person_folder.is_dir():
            continue

        person_file = person_folder / f"{person_folder.name}.md"
        if not person_file.exists():
            continue

        try:
            content = person_file.read_text(encoding="utf-8")
            frontmatter = parse_frontmatter(content)

            # Extract name from title (# First Last)
            title_match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
            name = (
                title_match.group(1)
                if title_match
                else person_folder.name.replace("_", " ")
            )

            # Extract pending action items from Notes & Action Items section
            action_items = extract_action_items(content)

            aliases = frontmatter.get("aliases", [])
            email = next((a for a in aliases if "@" in str(a)), "")

            company_encoded, company_display = get_company_from_tags(
                frontmatter.get("tags", [])
            )

            persons.append(
                {
                    "name": name,
                    "file": person_file.name,
                    "folder": person_folder.name,
                    "email": email,
                    "company": company_display,
                    "company_file": company_encoded,
                    "stage": frontmatter.get("stage", "Unknown"),
                    "last_contact": str(frontmatter.get("last_contact", "")),
                    "created": str(frontmatter.get("created", "")),
                    "type": frontmatter.get("type", None),
                    "action_items": action_items,
                }
            )
        except Exception as e:
            print(f"Error reading {person_file}: {e}")

    return persons


def extract_action_items(content: str) -> list[dict]:
    """Extract pending (unchecked) action items from Notes & Action Items section.

    Returns list of dicts with 'item' (the task text) and 'person_name' info.
    """
    action_items = []

    # Find the Notes & Action Items section
    section_match = re.search(
        r"##\s+Notes\s*&\s*Action\s*Items\s*\n(.*?)(?=\n##|\Z)",
        content,
        re.DOTALL | re.IGNORECASE,
    )

    if not section_match:
        return action_items

    section_content = section_match.group(1)

    # Find unchecked checkboxes: - [ ] some task
    unchecked = re.findall(r"-\s*\[\s*\]\s*(.+?)(?:\n|$)", section_content)

    for item in unchecked:
        # Clean up the item text
        item_text = item.strip()
        if item_text:  # Only add non-empty items
            action_items.append({"item": item_text})

    return action_items


def generate_dashboard(crm_root: Path, persons: list[dict]) -> str:
    """Generate Dashboard.md content."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    # Sort by last_contact (most recent first)
    persons_sorted = sorted(
        persons,
        key=lambda p: p["last_contact"] if p["last_contact"] else "0000-00-00",
        reverse=True,
    )

    # Identify contacts needing follow up (7+ days, not closed)
    week_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
    needs_followup = [
        p
        for p in persons_sorted
        if p["last_contact"]
        and p["last_contact"] < week_ago
        and p["stage"] not in ["Closed Won", "Closed Lost", "Churned"]
    ]

    def format_table(persons_list: list[dict]) -> str:
        if not persons_list:
            return "| - | - | - | - |"

        rows = []
        for p in persons_list:
            # Use markdown links for Obsidian table compatibility
            name_link = f"[{p['name']}](Persons/{p['folder']}/{p['file']})"
            company_link = (
                f"[{p['company']}](Companies/{p['company_file']}.md)"
                if p["company"]
                else "-"
            )
            rows.append(
                f"| {name_link} | {company_link} | {p['stage']} | {p['last_contact']} |"
            )

        return "\n".join(rows)

    def format_stakeholders_table(persons_list: list[dict]) -> str:
        """Format stakeholders table grouped by type, sorted by type then last_contact."""
        if not persons_list:
            return "| - | - | - | - | - |"

        # Filter to only persons with a type (not None and not empty)
        stakeholders = [
            p for p in persons_list if p.get("type") and p.get("type") != "None"
        ]

        if not stakeholders:
            return "| - | - | - | - | - |"

        # Sort by type, then by last_contact (most recent first)
        stakeholders_sorted = sorted(
            stakeholders,
            key=lambda p: (
                p["type"] if p["type"] else "",
                p["last_contact"] if p["last_contact"] else "0000-00-00",
            ),
        )

        rows = []
        for p in stakeholders_sorted:
            name_link = f"[{p['name']}](Persons/{p['folder']}/{p['file']})"
            company_link = (
                f"[{p['company']}](Companies/{p['company_file']}.md)"
                if p["company"]
                else "-"
            )
            rows.append(
                f"| {p['type']} | {name_link} | {company_link} | {p['stage']} | {p['last_contact']} |"
            )

        return "\n".join(rows)

    # Get stakeholders (contacts with a type defined, excluding None)
    stakeholders = [
        p for p in persons_sorted if p.get("type") and p.get("type") != "None"
    ]

    # Collect all pending action items
    all_action_items = []
    for p in persons_sorted:
        for item in p.get("action_items", []):
            all_action_items.append(
                {
                    "person_name": p["name"],
                    "person_folder": p["folder"],
                    "person_file": p["file"],
                    "item": item["item"],
                }
            )

    def format_action_items(items: list[dict]) -> str:
        if not items:
            return "*No pending items*"

        lines = []
        for i, item in enumerate(items, 1):
            name_link = f"[{item['person_name']}](Persons/{item['person_folder']}/{item['person_file']})"
            lines.append(f"{i}. **{name_link}**: {item['item']}")
        return "\n".join(lines)

    dashboard = f"""# CRM Dashboard
*Last updated: {now}*

## TODO - Pending Action Items ({len(all_action_items)})
*From Notes & Action Items across all contacts*

{format_action_items(all_action_items)}

## Needs Follow Up ({len(needs_followup)})
*No contact in 7+ days*

| Name | Company | Stage | Last Contact |
| :--- | :--- | :--- | :--- |
{format_table(needs_followup)}

## Stakeholders by Type ({len(stakeholders)})
*Grouped by type, sorted by type then last contact*

| Type | Name | Company | Stage | Last Contact |
| :--- | :--- | :--- | :--- | :--- |
{format_stakeholders_table(persons_sorted)}

## All Contacts ({len(persons_sorted)})

| Name | Company | Stage | Last Contact |
| :--- | :--- | :--- | :--- |
{format_table(persons_sorted)}

---
*Run `python CRM_Automation/Scripts/generate_dashboard.py` to refresh*
"""

    return dashboard


def main():
    script_dir = Path(__file__).parent
    crm_root = script_dir.parent.parent / "CRM"

    print(f"Scanning CRM at: {crm_root}")
    persons = get_persons(crm_root)
    print(f"Found {len(persons)} contacts")

    dashboard_content = generate_dashboard(crm_root, persons)

    dashboard_path = crm_root / "Dashboard.md"
    dashboard_path.write_text(dashboard_content, encoding="utf-8")
    print(f"Generated: {dashboard_path}")


if __name__ == "__main__":
    main()
