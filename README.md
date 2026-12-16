# PR CSV Sandbox

Exports merged GitHub pull requests to CSV.

## CSV export
- Includes one row for each merged pull request.
- Records the GitHub login, user ID, and profile URL for both the author and the merger.
- Reports additions and deletions from the pull request details.
- Preserves creation and merge timestamps in UTC and reports the elapsed time in seconds.
- Uses the signed-in GitHub CLI account to access the repository.

## Run the exporter

With Python 3 and the GitHub CLI installed, sign in with `gh auth login` and run the exporter from the repository root.

```sh
python3 export_merged_prs.py moujiandao/pr-csv-sandbox --output merged_prs.csv
```

The checked-in [CSV](merged_prs.csv) is the verified snapshot for the six exercise PRs (#1 through #6).

Run the unit tests with `python3 -B -m unittest -v`.
