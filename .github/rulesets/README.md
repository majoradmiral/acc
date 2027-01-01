# GitHub repository rulesets

These files are request bodies for GitHub repository rulesets. Keeping a JSON
file in the repository does not activate its rules; create the rulesets in
**Settings → Rules → Rulesets** or apply them through GitHub's repository
rulesets REST API.

- `main-branch-protection.json` requires pull requests and one approval before
  changes reach `main`, prevents deletion and force pushes, and requires review
  threads to be resolved.
- `sensitive-data-paths.json` blocks common local database, upload, environment,
  and private-key file paths from all branches.

The path restrictions only block listed paths; they do not detect personal
information embedded in other files. Keep `acc.db` and `uploads/` ignored, and
enable GitHub secret scanning and push protection where available. Review
exceptions with care rather than bypassing these rules.
