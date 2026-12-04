# Workflow

Every change reaches main through an issue, a branch and a pull request.
This page shows each step in order.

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

Each milestone starts with a planning session. It groups the milestone's planned work into issues, one capability each, and produces the issues for that milestone only.

| Output | Where |
|---|---|
| Issues | GitHub, each with a milestone |
| Bigger decisions | ADR in `docs/adr/NNNN-<slug>.md` with Context, Decision and Consequences |

## Issues

Each issue uses the Task form and covers a single capability in one PR, which may take more than one session. A squash merge turns each issue into a single commit on main, so a PR title that needs "and" between unrelated changes means two issues.

| Part | Rule |
|---|---|
| Size | A single capability in one PR, plus any small chore on the same files |
| Split | Only when the PR is too big to review in one sitting |
| Title | Imperative sentence without a full stop, e.g. `Add the issue template` |
| Goal | What is true when the work is done, and why, in 1 or 2 sentences in present simple |
| Done when | At most 5 outcomes you can see, in present simple and plain words, without a full stop, commands or output, e.g. `Password login over SSH is refused on both hosts` |
| Milestone | Exactly 1 |
| Label | Exactly 1 area for the main change: `repo`, `ansible`, `k8s`, `ci` or `docs`, plus `bug` when it applies |
| Duplicates | Closed with a comment as a duplicate or as merged into a bigger issue, never deleted |

## Branches

Each issue gets its own branch, named `<type>/<issue>-<slug>`. The type is the same as in the commit rules.

| Branch | Use |
|---|---|
| `feat/12-sshd-keys-only` | Work on issue 12 |
| `test/4-lint-error` | Proof PR for issue 4, closed without merge |

## Commits

Commits follow Conventional Commits, always with a scope. The same rules apply to PR titles, because the PR title becomes the commit on main.

- The format is `<type>(<scope>): <description>`.
- The description uses the imperative with a lowercase start, e.g. `add`, not `added`.
- The whole title has at most 72 characters and no full stop at the end.
- A body comes only when the title misses something important, in at most 3 sentences.
- A breaking change gets `!` after the scope, and the body says what to change.
- A commit holds a single logical change with its docs, and files go in by name with `git add <path>`.
- Secrets, serial numbers, UUIDs, `.env` files and build output never go in a commit.

| Type | Use |
|---|---|
| `feat` | Something new works: a role, a service, a script |
| `fix` | A correction to something that worked wrong |
| `refactor` | Same behaviour, different code |
| `test` | Only tests or checks |
| `docs` | Only documentation |
| `build` | Only build files and dependencies, e.g. `requirements-dev.txt` |
| `ci` | Only `.github/workflows/` |
| `chore` | Repo upkeep: `.gitignore`, `.gitattributes`, `LICENSE` |

## Commit scopes

The scope is a single lowercase word for the part of the repo that changes. A commit that touches several parts takes the scope of the main change.

| Files | Type and scope |
|---|---|
| `README.md` only | `docs(readme)` |
| Other docs | `docs(<topic>)`, e.g. `docs(workflow)` |
| `.gitignore`, `.gitattributes`, `LICENSE`, `SECURITY.md`, rest of `.github/` | `chore(repo)` |
| `.github/workflows/` | `ci(github)` |
| `ansible/` | `<type>(ansible)` |
| `renovate.json5` | `ci(renovate)` |

## Docs

Each page in `docs/` has a single type, and the type sets its title and sections. A page goes into the same PR as the change it describes, so the docs never lag behind the code.

| Type | Folder | Use | Title | Sections |
|---|---|---|---|---|
| Concept | `docs/` | How something works and why | Noun phrase, e.g. `Architecture` | Free, by topic |
| Procedure | `docs/procedures/` | One task from start to end | Gerund, e.g. `Installing k3s` | Prerequisites, Procedure, Verification, Additional resources |
| Runbook | `docs/runbooks/` | One failure and how to fix it | Symptom, e.g. `Node not ready` | Meaning, Impact, Diagnosis, Mitigation, Verification |
| ADR | `docs/adr/` | One bigger decision | Number and decision, e.g. `0001: Use k3s` | Context, Decision, Consequences |

| Change | Page in the same PR |
|---|---|
| A hand step that Git cannot take over | New procedure |
| A change to what runs: a layer, a host, a service | Updated `architecture.md` |
| A bigger decision with alternatives | New ADR |
| A new alert or a known failure | New runbook |
| A new page | New row in the index |

- `architecture.md` describes only what runs now, not the plan.
- A changed decision is a new ADR. The old one gets `Status: superseded by NNNN` and stays.
- The index `docs/README.md` lists every page in tables grouped by type: Concepts, Procedures, Runbooks and Decisions. ADRs go by number, the other pages in the order they were added.

## Pull requests

The PR body follows the template with two sections: "What changes" and "How it was checked".

| Part | Rule |
|---|---|
| Title | Commit format, at most 66 characters, describes the whole change |
| What changes | 2 or 3 sentences in present simple on what the PR does and why |
| Issue link | `Closes #<n>` alone on its line, or `Refs #<n>` when an item can only be proved on main or by a later PR |
| How it was checked | One sentence per "Done when" item, in the same order, with its result and without terminal output |
| Required check | lint, see [Lint check](#lint-check) |
| Proof PR | Branch `test/<issue>-<slug>`, title `test(<scope>): ...`, body `Proof for #<n>, closed without merge.` |

Each line under "How it was checked" takes one of these forms:

| Proof | Line |
|---|---|
| A check run on the branch | Past simple with its result, e.g. `A second site.yml run reported changed=0 on each host.` |
| A proof PR | `Proof PR #<pr> with <what> failed <which step>.` |
| A file in the PR | `<page or ADR> is in this PR.` |
| Only main can prove it | `<Outcome>: checked on main after the merge.` |
| Only a later PR can prove it | `<Outcome>: checked on the first <kind> PR after the merge.` |

Here `<pr>` is the number of the proof PR, and `<kind>` is the kind of PR that proves the item, e.g. Renovate.

## Lint check

The Lint workflow runs a single job, lint, on each pull request to main. The `protect-main` ruleset requires it to pass. A new push cancels the older run on the same pull request, and a run stops after 10 minutes.

The job runs these tools in order and stops at the first one that fails:

| Tool | Checks |
|---|---|
| gitleaks | Secrets and UUIDs in the commits of the pull request |
| yamllint | YAML syntax and style in the whole repo |
| actionlint | Workflow syntax, expressions and the shell scripts in `run:` steps |
| zizmor | Workflow security: template injection, permissions, credentials and pinning |
| ansible-lint | Ansible playbooks and roles |
| kubeconform | The manifests in `kubernetes/`, after kustomize builds them, against the Kubernetes and CRD schemas |
| `check-sops-secrets.py` | Each Secret in `kubernetes/` has SOPS metadata and only encrypted values |

- yamllint, zizmor and ansible-lint are pinned in `requirements-dev.txt`, so local runs use the same versions.
- actionlint runs from the official image `rhysd/actionlint`, pinned by tag and digest in `lint.yml`. The image includes ShellCheck, so local runs check the same shell scripts.
- gitleaks runs from the official image `gitleaks/gitleaks`, pinned by tag and digest in `lint.yml`, with the rules in `.gitleaks.toml`. The pre-commit hook uses the same version, see [Installing the pre-commit hook](procedures/installing-the-pre-commit-hook.md).
- gitleaks exits with 0 when git cannot read the history, so the gitleaks step also fails when it scans no commits.
- kustomize and kubeconform run from their official images, pinned by tag and digest in `.github/scripts/check-manifests.sh`. The Kubernetes version of the schemas matches the k3s version.
- CI has no age key, so a stub replaces KSOPS and kustomize builds each app without its SOPS Secrets.
- zizmor gets the workflow token, so it also checks through the GitHub API that each pinned commit comes from the action's own repository.
- Actions are pinned to a full commit SHA with a `# vX.Y.Z` comment.

## Argo CD diff

The Argo CD diff workflow comments on each pull request that changes `kubernetes/`. The comment shows what Argo CD changes in the cluster after the merge.

- argocd-diff-preview starts a temporary kind cluster with the same Argo CD chart version as the cluster. It renders every app from main and from the pull request and compares them.
- A stub replaces KSOPS, as in lint, so the comment never holds a decrypted Secret. A change to a SOPS Secret does not show in the diff.
- A new run edits the earlier comment instead of adding one.
- The workflow is not a required check, because a failed kind cluster says nothing about the change.

## Dependency updates

Renovate opens a pull request when a pinned version has a new release. Its config is in `renovate.json5`, and [ADR 0004](adr/0004-use-renovate.md) explains the choice.

| Group | Files | Title prefix |
|---|---|---|
| actions | `.github/workflows/` | `ci(github)` |
| gitleaks | `lint.yml` and `.pre-commit-config.yaml` | `ci(github)` |
| python tools | `requirements-dev.txt` | `build(repo)` |
| ansible collections | `ansible/requirements.yml` | `build(ansible)` |

- Renovate runs once a week and opens a pull request only for a release that is at least 7 days old.
- Each group gets a single pull request. The Dependency Dashboard issue lists every tracked dependency and its pending updates.
- A Dependabot alert gets its own pull request outside the weekly schedule.
- Action updates keep the full commit SHA and the version comment.
- A Renovate pull request is merged like any other. I read the release notes, wait for lint and merge it as in [Merging](#merging).

## Merging

The `protect-main` ruleset allows only squash merges into main, with signed commits, a passing lint check and an up-to-date branch. The squash commit is the PR title with ` (#<pr>)` and an empty body, except for the `Co-authored-by` line GitHub adds to a Renovate PR.

1. Check that lint passes:

   ```bash
   gh pr checks <pr>
   ```

   Here `<pr>` is the pull request number.

2. Merge the PR. This deletes the local and remote branch and switches to main:

   ```bash
   gh pr merge <pr> --squash --delete-branch
   ```

3. Pull the squash commit:

   ```bash
   git pull
   ```

## Closing

I tick a "Done when" box only after I have run its check and the PR has its line under "How it was checked".

- With `Closes #<n>`, every box is ticked before the merge, and the merge closes the issue without a comment.
- With `Refs #<n>`, the boxes proven on the branch are ticked before the merge. The rest are ticked after their proof on main, and then I close the issue by hand.
- An item that cannot be proven in reasonable time moves to a follow-up issue, and the closing comment says which item moved.

Comments on issues and proof PRs take one of these forms:

| When | Where | Text |
|---|---|---|
| A `Refs` issue closed by hand | Issue | `Done in #<pr>.` |
| Work across 2 PRs | Issue | `Done in #<pr> and #<pr>.` |
| A follow-up issue, a changed decision or an item moved to a follow-up | Issue | `Done in #<pr>.`, a sentence on what changed, and `Follow-up:` |
| A change without a PR | Issue | `Done in the repository settings.` |
| A changed "Done when" on an open issue | Issue | `Changed the <ordinal> "Done when" item to <what>, because <why>.` |
| A closed proof PR | Proof PR | `<What the check did, with the step and the rule>. This proves the <ordinal> "Done when" item of #<n>.` |
| A duplicate or merged issue | Issue | `Duplicate of #<m>.` or `Merged into #<m>.` |

Here `<ordinal>` is the item's place in the list, e.g. second, and `<m>` is the issue that stays open. A closing comment with a follow-up has this format:

```text
Done in #<pr>. The SHA check for Action updates waits for the next Action release.

Follow-up: #<n>, #<n>
```

- A second sentence after `Done in` comes only when it must say where or what: a changed decision, or which item moved to a follow-up.
- `Follow-up:` lists only issue numbers, without a full stop, and only when there are any.
- A comment on an issue has no backticks. A proof PR comment names files and rules in backticks.
- No comment has headings or lists, and each paragraph is a single line.
- Anything left over becomes a new issue or goes into an existing one.
- When the last issue of a milestone closes, the README roadmap gets updated and the milestone closes.
