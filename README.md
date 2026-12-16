# PR CSV Sandbox

Exports merged GitHub pull requests to CSV.

## CSV export
- Includes one row for each merged pull request.
- Records the GitHub login, user ID, and profile URL for both the author and the merger.
- Reports additions and deletions from the pull request details.
- Preserves creation and merge timestamps in UTC and reports the elapsed time in seconds.
- Uses the signed-in GitHub CLI account to access the repository.
