# 0004: Use Renovate

Status: accepted

This record covers how the pinned versions in the repo get their updates. It is added with the Renovate config in #40.

## Context

- Every version in the repo is pinned: Actions by commit SHA, images by tag and digest, Python tools, Ansible collections and the gitleaks hook by version.
- A pinned version gets no fixes by itself. Each update needs a pull request that passes the lint check.
- Dependabot is built into GitHub. It has no regex managers, so it cannot read the gitleaks image in a `run:` step, and it does not track Argo CD apps or Kustomize.
- Renovate runs as the free Mend app on this repo only. It reads the Dependabot alerts, so security fixes still come from the GitHub advisory data.
- The Cluster milestone adds Helm charts, Argo CD apps and the k3s version, which Renovate tracks as well.

## Decision

Renovate opens the update pull requests, with its config in `renovate.json5`. Dependabot alerts are on, and Dependabot security updates stay off.

## Consequences

- Each ecosystem gets a weekly grouped pull request, so updates come in a few small reviews.
- A release waits 7 days before its pull request, so a broken or withdrawn release rarely reaches the repo.
- The gitleaks image and the hook move to a new version in a single pull request, as ADR 0003 requires.
- The Mend app has write access to the repo, so it can push branches and open pull requests.
- Renovate reads its config only from main, so a config change works only after its merge.
- The pre-commit manager is in beta, so its pull requests need a closer look.
