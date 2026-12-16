"""Export merged GitHub pull requests to CSV using an authenticated gh CLI."""

import argparse
import csv
from datetime import datetime
import json
from pathlib import Path
import subprocess


FIELDS = (
    "pr_number", "pr_title", "pr_url",
    "author_login", "author_id", "author_profile_url",
    "merger_login", "merger_id", "merger_profile_url",
    "additions", "deletions", "created_at", "merged_at", "merge_elapsed_seconds",
)


def github(endpoint, *flags):
    response = subprocess.run(
        ["gh", "api", "--hostname", "github.com", endpoint, *flags],
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return json.loads(response.stdout)


def pr_row(pr):
    author = pr["user"]
    merger = pr["merged_by"]
    created_at = pr["created_at"]
    merged_at = pr["merged_at"]
    created = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    merged = datetime.fromisoformat(merged_at.replace("Z", "+00:00"))
    return {
        "pr_number": pr["number"],
        "pr_title": pr["title"],
        "pr_url": pr["html_url"],
        "author_login": author["login"],
        "author_id": author["id"],
        "author_profile_url": author["html_url"],
        "merger_login": merger["login"],
        "merger_id": merger["id"],
        "merger_profile_url": merger["html_url"],
        "additions": pr["additions"],
        "deletions": pr["deletions"],
        "created_at": created_at,
        "merged_at": merged_at,
        "merge_elapsed_seconds": int((merged - created).total_seconds()),
    }


def export(repo, output):
    endpoint = f"repos/{repo}/pulls"
    pages = github(f"{endpoint}?state=closed&per_page=100", "--paginate", "--slurp")
    rows = [
        pr_row(github(f"{endpoint}/{summary['number']}"))
        for page in pages
        for summary in page
        if summary["merged_at"]
    ]
    with output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", help="GitHub repository as OWNER/REPO")
    parser.add_argument("--output", type=Path, default=Path("merged_prs.csv"))
    args = parser.parse_args()
    try:
        count = export(args.repo, args.output)
    except subprocess.CalledProcessError as error:
        parser.exit(1, f"GitHub API request failed (gh exit status {error.returncode}).\n")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"CSV export failed: {error}\n")
    print(f"Exported {count} merged pull request(s) to {args.output}")


if __name__ == "__main__":
    main()
