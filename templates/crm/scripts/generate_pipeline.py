#!/usr/bin/env python3
"""
CRM Pipeline Kanban Generator
Scans all person files and generates Pipeline.md with Kanban board.
"""

import os
import re
from datetime import datetime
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
    """Decode company name from tag-encoded format."""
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
            dotted_tld = "." + tld[1:]
            return format_base_name(base) + dotted_tld

    return encoded_name.replace("_", " ")


def format_base_name(base: str) -> str:
    """Format the base part of a company name."""
    if not base:
        return ""
    return base.replace("_", " ")


def extract_executive_summary(content: str, max_length: int = 100) -> str:
    """Extract first line of Executive Summary section."""
    section_match = re.search(
        r"##\s+Executive\s+Summary\s*\n(.*?)(?=\n##|\Z)",
        content,
        re.DOTALL | re.IGNORECASE,
    )

    if not section_match:
        return ""

    summary_text = section_match.group(1).strip()
    # Get first line only
    first_line = summary_text.split("\n")[0].strip()

    if not first_line:
        return ""

    # Truncate if too long
    if len(first_line) > max_length:
        first_line = first_line[: max_length - 3] + "..."

    return first_line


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

            # Extract name from title
            title_match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
            name = (
                title_match.group(1)
                if title_match
                else person_folder.name.replace("_", " ")
            )

            aliases = frontmatter.get("aliases", [])
            email = next((a for a in aliases if "@" in str(a)), "")

            company_encoded, company_display = get_company_from_tags(
                frontmatter.get("tags", [])
            )

            # Extract executive summary
            summary = extract_executive_summary(content)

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
                    "summary": summary,
                }
            )
        except Exception as e:
            print(f"Error reading {person_file}: {e}")

    return persons


def generate_pipeline(persons: list[dict]) -> str:
    """Generate Pipeline.md content with Kanban board."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    # Define stage order
    stage_order = [
        "Lead",
        "Tester",
        "Demo",
        "Trial",
        "Negotiation",
        "Closed Won",
        "Closed Lost",
        "Churned",
    ]

    # Group persons by stage
    stages = {stage: [] for stage in stage_order}
    for person in persons:
        stage = person.get("stage", "Unknown")
        if stage in stages:
            stages[stage].append(person)
        else:
            stages["Lead"].append(person)  # Unknown goes to Lead

    # Sort each stage by last_contact (newest first)
    for stage in stages:
        stages[stage] = sorted(
            stages[stage],
            key=lambda p: p["last_contact"] if p["last_contact"] else "0000-00-00",
            reverse=True,
        )

    def format_card(person: dict) -> str:
        """Format a single kanban card."""
        lines = []

        # Name + company
        if person["company"]:
            name_line = f"- [ ] [{person['name']}](Persons/{person['folder']}/{person['file']}) — {person['company']}"
        else:
            name_line = (
                f"- [ ] [{person['name']}](Persons/{person['folder']}/{person['file']})"
            )
        lines.append(name_line)

        # Last contact
        if person["last_contact"]:
            lines.append(person["last_contact"])

        return "\n".join(lines)

    # Build kanban board (sections start directly with ##)
    sections = []

    for stage in stage_order:
        stage_persons = stages[stage]
        sections.append(f"## {stage}")
        sections.append("")

        if not stage_persons:
            sections.append("*No contacts*")
        else:
            for person in stage_persons:
                sections.append(format_card(person))
                sections.append("")

        sections.append("")

    # Remove trailing newlines
    while sections and sections[-1] == "":
        sections.pop()

    pipeline = f"""---
kanban-plugin: board
---

# CRM Pipeline
*Last updated: {now}*

{chr(10).join(sections)}

---
*Run `python CRM_Automation/Scripts/generate_pipeline.py` to refresh*

%% kanban:settings
```
{{"kanban-plugin":"board","list-collapse":[false,false,false,false,false,false,false,false]}}
```
%%"""

    return pipeline


def main():
    script_dir = Path(__file__).parent
    crm_root = script_dir.parent.parent / "CRM"

    print(f"Scanning CRM at: {crm_root}")
    persons = get_persons(crm_root)
    print(f"Found {len(persons)} contacts")

    pipeline_content = generate_pipeline(persons)

    pipeline_path = crm_root / "Pipeline.md"
    pipeline_path.write_text(pipeline_content, encoding="utf-8")
    print(f"Generated: {pipeline_path}")


if __name__ == "__main__":
    main()
