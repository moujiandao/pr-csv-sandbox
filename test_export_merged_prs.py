import csv
from contextlib import redirect_stderr
from io import StringIO
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import export_merged_prs as exporter


REPO = "example/sandbox"
ENDPOINT = f"repos/{REPO}/pulls"
DETAIL = {
    "number": 7,
    "title": 'Fix "café", edge case\nUpdate the example',
    "html_url": "https://github.com/example/sandbox/pull/7",
    "user": {
        "login": "pr-author", "id": 101, "html_url": "https://github.com/pr-author",
    },
    "merged_by": {
        "login": "pr-merger", "id": 202, "html_url": "https://github.com/pr-merger",
    },
    "additions": 9,
    "deletions": 2,
    "created_at": "2026-01-01T23:59:50Z",
    "merged_at": "2026-01-02T00:00:25Z",
}
EXPECTED_ROW = {
    "pr_number": 7,
    "pr_title": DETAIL["title"],
    "pr_url": "https://github.com/example/sandbox/pull/7",
    "author_login": "pr-author",
    "author_id": 101,
    "author_profile_url": "https://github.com/pr-author",
    "merger_login": "pr-merger",
    "merger_id": 202,
    "merger_profile_url": "https://github.com/pr-merger",
    "additions": 9,
    "deletions": 2,
    "created_at": "2026-01-01T23:59:50Z",
    "merged_at": "2026-01-02T00:00:25Z",
    "merge_elapsed_seconds": 35,
}


class ExportMergedPullRequestsTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.output = Path(directory.name) / "merged_prs.csv"

    def test_maps_all_fields_and_calculates_elapsed_time_across_midnight(self):
        self.assertEqual(exporter.pr_row(DETAIL), EXPECTED_ROW)

    @patch("export_merged_prs.subprocess.run")
    def test_exports_merged_prs_from_multiple_pages_and_quotes_titles(self, run):
        pages = [
            [{"number": 6, "merged_at": None}, {"number": 7, "merged_at": DETAIL["merged_at"]}],
            [{"number": 8, "merged_at": DETAIL["merged_at"]}],
        ]
        second_pr = {**DETAIL, "number": 8, "html_url": f"https://github.com/{REPO}/pull/8"}
        run.side_effect = [
            subprocess.CompletedProcess([], 0, stdout=json.dumps(payload))
            for payload in (pages, DETAIL, second_pr)
        ]

        self.assertEqual(exporter.export(REPO, self.output), 2)

        commands = [request.args[0] for request in run.call_args_list]
        prefix = ["gh", "api", "--hostname", "github.com"]
        self.assertEqual(commands, [
            [*prefix, f"{ENDPOINT}?state=closed&per_page=100", "--paginate", "--slurp"],
            [*prefix, f"{ENDPOINT}/7"],
            [*prefix, f"{ENDPOINT}/8"],
        ])
        with self.output.open(encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            self.assertEqual(reader.fieldnames, list(EXPECTED_ROW))
            first_row, second_row = reader
        self.assertEqual(first_row, {key: str(value) for key, value in EXPECTED_ROW.items()})
        self.assertEqual(second_row["pr_number"], "8")

    @patch("export_merged_prs.github", return_value=[[{"number": 6, "merged_at": None}]])
    def test_writes_header_when_no_prs_were_merged(self, github):
        self.assertEqual(exporter.export(REPO, self.output), 0)
        self.assertEqual(github.call_count, 1)
        with self.output.open(encoding="utf-8", newline="") as file:
            self.assertEqual(list(csv.reader(file)), [list(EXPECTED_ROW)])

    @patch("export_merged_prs.github")
    def test_cli_reports_api_failure_without_replacing_existing_csv(self, github):
        self.output.write_text("previous export\n", encoding="utf-8")
        github.side_effect = [
            [[{"number": 7, "merged_at": DETAIL["merged_at"]}]],
            subprocess.CalledProcessError(1, ["gh", "api", f"{ENDPOINT}/7"]),
        ]
        stderr = StringIO()
        with patch("sys.argv", ["export_merged_prs.py", REPO, "--output", str(self.output)]):
            with redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                exporter.main()

        self.assertEqual(error.exception.code, 1)
        self.assertIn("GitHub API request failed", stderr.getvalue())
        self.assertEqual(self.output.read_text(encoding="utf-8"), "previous export\n")


if __name__ == "__main__":
    unittest.main()
