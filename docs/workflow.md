# Workflow

Every change reaches main through an issue, a branch and a pull request.

```mermaid
flowchart LR
    plan[Milestone planning] --> issue[Issue]
    issue --> branch[Branch]
    branch --> commits[Commits]
    commits --> pr[Pull request]
    pr --> lint[CI lint]
    lint --> merge[Squash merge]
    merge --> close[Issue closed]
```

## Planning

Each milestone starts with a planning session. It produces the milestone's issues and an ADR for each bigger decision.

## Issues

Each issue uses the Task form, with an imperative title, a Goal and a "Done when" list.

- An issue is a single capability in one PR, plus any small chore on the same files. It may take more than one session.
- A PR title that needs "and" between unrelated changes means two issues. An issue is split only when its PR is too big to review in one sitting.
- "Done when" has at most 5 outcomes you can see, e.g. `Password login over SSH is refused on both hosts`.
- Each issue has a milestone and one area label: `repo`, `ansible`, `k8s`, `ci` or `docs`, plus `bug` when it applies.
- A duplicate is closed with a comment, never deleted.

## Branches

Each issue gets a branch named `<type>/<issue>-<slug>`, e.g. `feat/12-sshd-keys-only`. A proof PR shows that a check blocks something, uses `test/<issue>-<slug>` and is closed without merge.

## Commits

Commits and PR titles follow Conventional Commits with a scope: `<type>(<scope>): <description>`. The squash merge turns the PR title into the commit on main.

- The type is `feat`, `fix`, `refactor`, `test`, `docs`, `build`, `ci` or `chore`.
- The description is imperative with a lowercase start, and the title has at most 72 characters and no full stop.
- A body comes only when the title misses something important.
- A commit holds a single logical change with its docs, and files go in by name.
- Secrets, serial numbers, UUIDs and build output never go in a commit.
- The commit-msg hook from [Installing the Git hooks](procedures/installing-the-git-hooks.md) checks each commit message against these rules.

| Files | Scope |
|---|---|
| `README.md` only | `docs(readme)` |
| Other docs | `docs(<topic>)`, e.g. `docs(workflow)` |
| `.github/workflows/` | `ci(github)` |
| Rest of `.github/`, `.gitignore`, `LICENSE`, `SECURITY.md` | `chore(repo)` |
| `ansible/` | `<type>(ansible)` |
| `kubernetes/` | `<type>(k8s)` |
| `renovate.json5` | `ci(renovate)` |

## Docs

A page goes into the same PR as the change it describes. Its type sets its folder and sections.

| Type | Folder | Sections |
|---|---|---|
| Concept | `docs/` | Free, by topic |
| Procedure | `docs/procedures/` | Prerequisites, Procedure, Verification, Additional resources |
| Runbook | `docs/runbooks/` | Meaning, Impact, Diagnosis, Mitigation, Verification |
| ADR | `docs/adr/` | Context, Decision, Consequences |

| Change | Page |
|---|---|
| A hand step that Git cannot take over | New procedure |
| A change to what runs | Updated `architecture.md` |
| A bigger decision with alternatives | New ADR |
| A new alert or a known failure | New runbook |

- A changed decision is a new ADR, and the old one gets `Status: superseded by NNNN`.
- Each new page gets a row in the [docs index](README.md).

## Pull requests

The PR title follows the commit format, with at most 66 characters for the whole change. The body has the two sections of the template.

- "What changes" has 2 or 3 sentences, then `Closes #<n>`, or `Refs #<n>` when an item can only be proven on main or by a later PR.
- "How it was checked" has a sentence per "Done when" item, in the same order, in one of these forms:

| Proof | Line |
|---|---|
| A check run on the branch | Past simple with its result, e.g. `A second site.yml run reported changed=0 on each host.` |
| A proof PR | `Proof PR #<pr> with <what> failed <which step>.` |
| A file in the PR | `<page or ADR> is in this PR.` |
| Only main can prove it | `<Outcome>: checked on main after the merge.` |
| Only a later PR can prove it | `<Outcome>: checked on the first <kind> PR after the merge.` |

## Lint check

The lint job runs on each pull request to main and stops at the first tool that fails.

| Tool | Checks |
|---|---|
| `commit_text.py` | The PR title against the commit rules |
| gitleaks | Secrets and UUIDs in the commits of the PR |
| typos | Spelling in Markdown, in British English |
| yamllint | YAML in the whole repo |
| actionlint | Workflows and their shell scripts |
| zizmor | Workflow security |
| ansible-lint | Ansible playbooks and roles |
| kubeconform | The built manifests in `kubernetes/` against the Kubernetes and CRD schemas |
| `check-sops-secrets.py` | Every Secret in `kubernetes/` is encrypted with SOPS |

- Every tool is pinned, so local runs use the same versions as CI.
- The title check runs again when the PR title changes, so a fixed title needs no new push.
- gitleaks exits with 0 when git cannot read the history, so the step also fails when it scans no commits.
- CI has no age key, so a stub replaces KSOPS and the SOPS Secrets stay out of the build.
- zizmor checks through the GitHub API that each pinned commit comes from the action's own repository.

## Argo CD diff

The Argo CD diff workflow comments on each pull request that changes `kubernetes/`. The comment shows what Argo CD changes in the cluster after the merge.

- It renders every app from main and from the PR in a temporary kind cluster with the same Argo CD chart.
- The KSOPS stub from lint keeps decrypted Secrets out of the comment, so a SOPS Secret change does not show.
- It is not a required check, because a failed kind cluster says nothing about the change.

## Dependency updates

Renovate opens a weekly pull request per group, only for releases at least 7 days old. The groups are in `renovate.json5`, and [ADR 0004](adr/0004-use-renovate.md) explains the choice.

- The Dependency Dashboard issue lists every tracked dependency and its pending updates.
- A Dependabot alert gets its own pull request outside the schedule.
- k3s gets a pull request per minor version, because Kubernetes upgrades one minor version at a time.
- A k3s or `k3s-selinux` update reaches the hosts only when `site.yml` runs, as in [Running the host playbooks](procedures/running-the-host-playbooks.md).
- I read the release notes before the merge.

## Merging

The `protect-main` ruleset allows only squash merges, with signed commits, a passing lint check and an up-to-date branch. The squash commit is the PR title with ` (#<pr>)`, and only a Renovate PR adds a `Co-authored-by` line.

1. Check that lint passes:

   ```bash
   gh pr checks <pr>
   ```

2. Merge the PR, which deletes its branch and switches to main:

   ```bash
   gh pr merge <pr> --squash --delete-branch
   ```

3. Pull the squash commit:

   ```bash
   git pull
   ```

## Closing

I tick a "Done when" box only after its check ran and the PR has its line under "How it was checked".

- With `Closes #<n>`, every box is ticked before the merge, and the merge closes the issue.
- With `Refs #<n>`, the rest of the boxes are ticked after their proof on main, and I close the issue by hand.
- An item that cannot be proven in reasonable time moves to a follow-up issue, like anything else left over.
- The PR of a milestone's last issue updates the README roadmap, and the milestone closes after its merge.

| When | Comment |
|---|---|
| A `Refs` issue closes by hand | `Done in #<pr>.` or `Done in #<pr> and #<pr>.` |
| A change without a PR | `Done in the repository settings.` |
| "Done when" changes on an open issue | `Changed the <ordinal> "Done when" item to <what>, because <why>.` |
| A proof PR closes | `<What the check did>. This proves the <ordinal> "Done when" item of #<n>.` |
| A duplicate or merged issue | `Duplicate of #<m>.` or `Merged into #<m>.` |

A changed decision or a moved item adds a sentence after `Done in`, and a `Follow-up:` line with the issue numbers:

```text
Done in #<pr>. The SHA check for Action updates waits for the next Action release.

Follow-up: #<n>
```
