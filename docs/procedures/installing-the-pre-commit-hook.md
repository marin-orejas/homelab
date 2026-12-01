# Installing the pre-commit hook

This page installs the gitleaks pre-commit hook on the desktop. Before each commit, the hook scans the staged changes for secrets and UUIDs.

## Prerequisites

- A venv in the repo root with `requirements-dev.txt` installed, as in steps 1 to 3 of [Running the host playbooks](running-the-host-playbooks.md).
- Git without `core.hooksPath` set. pre-commit refuses to install its hook when it is set.

## Procedure

1. Activate the venv:

   ```bash
   . .venv/bin/activate
   ```

2. Install the hook into `.git/hooks/`:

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

## Additional resources

- [pre-commit](https://pre-commit.com/)
- [gitleaks](https://github.com/gitleaks/gitleaks)
