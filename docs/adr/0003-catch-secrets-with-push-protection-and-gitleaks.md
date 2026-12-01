# 0003: Catch secrets with push protection and gitleaks

Status: accepted

This record covers how secrets and UUIDs are kept out of the repo. It is added with the gitleaks hook and check in #39.

## Context

- The repo is public, so a secret in any pushed commit is public. UUIDs are banned too, because they identify the hardware.
- GitHub push protection refuses a push that holds a known token format, such as a GitHub personal access token. It does not know UUIDs or every token format.
- gitleaks finds secrets with its default rules and with own rules, such as a rule for UUIDs.
- As a pre-commit hook, gitleaks stops a secret before the commit. It runs only where the hook is installed, and `git commit --no-verify` skips it.
- In the lint check, gitleaks cannot be skipped. It runs only after the push, when the branch is already on GitHub.

## Decision

Secret scanning and push protection are on for the repo. gitleaks runs as a pre-commit hook on the desktop and in the required lint check, with the same version and the rules in `.gitleaks.toml`.

## Consequences

- A secret or a UUID is stopped on the desktop before it enters a commit.
- A commit that skips the hook still fails the lint check, so it cannot reach main.
- A known token format is refused at the push, before it reaches GitHub.
- A UUID that skips the hook is on a pushed branch until the branch is fixed. The lint check only keeps it off main.
- A UUID that is not secret, for example in a Kubernetes manifest, needs an allowlist entry in `.gitleaks.toml`.
- The image in `lint.yml` and the hook in `.pre-commit-config.yaml` move to a new gitleaks version together.
