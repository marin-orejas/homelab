# Installing the Git hooks

This page installs 2 Git hooks on the desktop through pre-commit. gitleaks scans each commit for secrets and UUIDs, and `commit_text.py` checks its message against the commit rules.

## Prerequisites

- A venv in the repo root with `requirements-dev.txt` installed, as in steps 1 to 3 of [Running the host playbooks](running-the-host-playbooks.md).
- Git without `core.hooksPath` set. pre-commit refuses to install its hooks when it is set.

## Procedure

1. Activate the venv:

   ```bash
   . .venv/bin/activate
   ```

2. Install the pre-commit and commit-msg hooks into `.git/hooks/`:

   ```bash
   pre-commit install
   ```

3. Build gitleaks at the version in `.pre-commit-config.yaml`. pre-commit downloads Go first when the desktop has none, so the first run takes a few minutes:

   ```bash
   pre-commit install-hooks
   ```

## Verification

1. Stage a file with a random UUID:

   ```bash
   uuidgen > leak-test.txt
   git add leak-test.txt
   ```

2. Try to commit it. The hook stops the commit:

   ```bash
   git commit -m "test(repo): commit a UUID"
   ```

   The output is similar to:

   ```text
   Detect hardcoded secrets.................................................Failed
   - hook id: gitleaks
   - exit code: 1

   Finding:     REDACTED
   Secret:      REDACTED
   RuleID:      uuid
   Entropy:     3.641604
   File:        leak-test.txt
   Line:        1
   Fingerprint: leak-test.txt:uuid:1
   ```

3. Remove the test file:

   ```bash
   git rm --cached leak-test.txt
   rm leak-test.txt
   ```

4. Commit with a subject in the past tense. The commit-msg hook stops the commit:

   ```bash
   git commit --allow-empty -m "ci(github): added the title check"
   ```

   The output is similar to:

   ```text
   Detect hardcoded secrets.............................(no files to check)Skipped
   Check the commit message against the commit rules........................Failed
   - hook id: commit-rules
   - exit code: 1

   commit message breaks the commit rules (docs/workflow.md, Commits):
     subject: "added" is past tense: use the imperative, e.g. "add", not "added"
   ```

## Additional resources

- [pre-commit](https://pre-commit.com/)
- [gitleaks](https://github.com/gitleaks/gitleaks)
- [Commits in the workflow](../workflow.md#commits)
