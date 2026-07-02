#!/usr/bin/env python3
"""Onboard a machine into the company's Git repo hierarchy.

Drop this script where the company folder should be created. Customize the
repo URLs, then run it. The script checks that Git is installed, clones or uses
the master repo, then adds each nested repo to its configured path.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

# EDIT ONLY THIS BLOCK.
# Set the master repo folder name and HTTPS remote URL.
MASTER_REPO_PATH = "my-company"
MASTER_REPO_URL = "https://github.com/your-org/my-company.git"

# Set the nested repos to add inside the master repo.
# Format: (local path inside the master repo, HTTPS remote Git URL)
NESTED_REPOS = [
    ("50-Legal", "https://github.com/your-org/my-company-legal.git"),
    ("51-Finance", "https://github.com/your-org/my-company-finance.git"),
    ("52-HR-GDPR", "https://github.com/your-org/my-company-hr-gdpr.git"),
    ("53-Investors", "https://github.com/your-org/my-company-investors.git"),
    ("99-Archive", "https://github.com/your-org/my-company-archive.git"),
]
# STOP EDITING HERE.


def run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, capture_output=True, text=True)


def require_git() -> None:
    if shutil.which("git"):
        return

    raise SystemExit(
        "Git is not installed or not available in PATH.\n"
        "Install Git first, then run this script again.\n"
        "If you are unsure how, ask your AI agent: "
        "'Help me install Git on my operating system.'"
    )


def can_read_repo(url: str) -> bool:
    return run(["git", "ls-remote", url]).returncode == 0


def clone_repo(path: Path, url: str) -> str:
    target = Path(path)
    if target.exists() and any(target.iterdir()):
        return "exists"
    target.parent.mkdir(parents=True, exist_ok=True)
    return "added" if run(["git", "clone", url, str(target)]).returncode == 0 else "skipped"


def is_placeholder(url: str) -> bool:
    return "your-org" in url or "example.com" in url or not url.strip()


def prepare_master_repo() -> Path:
    master_path = Path(MASTER_REPO_PATH)

    if is_placeholder(MASTER_REPO_URL):
        raise SystemExit("Customize MASTER_REPO_URL before running this script.")

    if master_path.exists() and any(master_path.iterdir()):
        print(f"Master repo already present: {master_path}")
        return master_path

    if not can_read_repo(MASTER_REPO_URL):
        raise SystemExit(
            f"Cannot access master repo: {MASTER_REPO_URL}\n"
            "Check the URL and your Git credentials, then run this script again."
        )

    if clone_repo(master_path, MASTER_REPO_URL) != "added":
        raise SystemExit(f"Could not add master repo: {MASTER_REPO_URL}")

    print(f"Added master repo: {master_path}")
    return master_path


def main() -> None:
    require_git()
    master_path = prepare_master_repo()

    added: list[str] = []
    skipped: list[str] = []
    existing: list[str] = []

    for path, url in NESTED_REPOS:
        if is_placeholder(url):
            skipped.append(f"{path} (customize URL first)")
            continue
        if not can_read_repo(url):
            skipped.append(f"{path} (no access or missing remote)")
            continue
        result = clone_repo(master_path / path, url)
        if result == "added":
            added.append(path)
        elif result == "exists":
            existing.append(path)
        else:
            skipped.append(path)

    print(f"Added: {', '.join(added) or 'none'}")
    print(f"Already present: {', '.join(existing) or 'none'}")
    print(f"Skipped: {', '.join(skipped) or 'none'}")


if __name__ == "__main__":
    main()
