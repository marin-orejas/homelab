# Workflow

Every change reaches main through a branch and a pull request. This page covers the process rules behind `.github/workflows/` and `renovate.json5`.

## Issues and branches

- Open an issue only for larger tasks, such as a new app, and for bugs. Small changes go straight to a pull request.
- Use the Task template with a Goal and at most 5 observable "Done when" outcomes.
- Area labels are `repo`, `ansible`, `k8s`, `ci`, `docs` and `tofu`, plus `bug` when it applies.
- Name branches `<type>/<slug>`, or `<type>/<issue>-<slug>` for an issue. Proof pull requests that test a blocking check use `test/<slug>` and close without merge.

## Commits and pull requests

Commits and pull request titles follow Conventional Commits with a scope: `<type>(<scope>): <description>`. The squash merge turns the pull request title into the commit on main.

- Types are `feat`, `fix`, `refactor`, `test`, `docs`, `build`, `ci` and `chore`.
- Write imperative lowercase descriptions with no full stop, up to 72 characters for commits and 66 for pull request titles.
- Stage files by name, never with `git add -A`, and keep secrets, serial numbers and UUIDs out of commits.
- Fill "What changes" and "How it was checked" from the template. Add `Closes #<n>` when every "Done when" item is proven on the branch, or `Refs #<n>` when proof waits for main.

| Files | Scope |
|---|---|
| `README.md` only | `docs(readme)` |
| Other docs | `docs(<topic>)` |
| `.github/workflows/` | `ci(github)` |
| Rest of `.github/`, `.gitignore`, `LICENSE`, `SECURITY.md` | `chore(repo)` |
| `ansible/` | `<type>(ansible)` |
| `kubernetes/` | `<type>(k8s)` |
| `tofu/` | `<type>(tofu)` |
| `renovate.json5` | `ci(renovate)` |

## CI checks

- gitleaks exits with 0 when git cannot read history, so the lint step also fails when it scans no commits.
- ansible-lint runs only when a pull request changes `ansible/`, linter configs or `lint.yml`, keeping other runs around 1 min.
- CI has no age key, so `ksops-stub.sh` replaces KSOPS and keeps decrypted Secrets out of kubeconform and the Argo CD diff comment.
- The Argo CD diff check is not required because a failed kind cluster says nothing about the change. Pull requests that touch `kubernetes/` merge without `--auto`, after reading the diff comment.

## Dependency updates

- Renovate runs across all of Monday (`* * * * 1`) because `schedule:weekly` opens only a 4 h UTC window.
- Docker images use `timestamp-optional` because `ghcr.io` omits release timestamps and a strict 7-day wait holds them forever.
- Renovate opens a pull request per k3s minor version. Updates reach hosts only when `site.yml` runs, see [Operations](operations.md).
- shortlink digests automerge at any time once lint passes, and I read release notes before merging other updates.

## Merging

The `protect-main` ruleset requires squash merges, signed commits, a passing lint check and an up-to-date branch.

1. Check that lint passes:

   ```bash
   gh pr checks <pr>
   ```

2. Merge the pull request, which deletes its branch and switches to main:

   ```bash
   gh pr merge <pr> --squash --delete-branch
   ```

3. Pull the squash commit:

   ```bash
   git pull
   ```

## Versioning and releases

Argo CD deploys continuously from main without tags for routine changes. Signed annotated SemVer tags mark milestones only.

- Pre-release tags (`v2.0.0-rc.1`) freeze a commit before risky drills, while the previous stable release stays latest.
- Minor tags (`v2.1.0`, `v2.2.0`) mark each new app or major platform addition, and major tags mark architectural changes.
- Published tags never move or get rewritten, and patch tags are skipped unless a fix needs its own release notes.
