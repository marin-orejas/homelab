# Homelab

![Status: in progress](https://img.shields.io/badge/status-in%20progress-bf8700?style=flat-square)
[![License](https://img.shields.io/github/license/marin-orejas/homelab?style=flat-square)](LICENSE)

Single-node k3s lab on an Intel NUC, run with Ansible, Argo CD and pull requests to a protected main branch.
Version 2 is in progress, and version 1, a Docker Compose media server, is kept at the [v1.0.0 release](https://github.com/marin-orejas/homelab/releases/tag/v1.0.0).

```mermaid
flowchart LR
    subgraph github["GitHub"]
        renovate["Renovate"] -- weekly PR --> pr["Pull request"]
        pr -- "lint check, Argo CD diff, squash merge" --> main["main"]
    end
    subgraph desktop["Fedora desktop"]
        ansible["Ansible"]
        kubectl["kubectl"]
        subgraph staging["staging-rhel: KVM VM, RHEL 10"]
            k3s_staging["k3s"]
        end
    end
    subgraph nuc["nuc-rhel: NUC, RHEL 10"]
        k3s_nuc["k3s"]
        argocd["Argo CD"]
    end
    desktop -- PR --> pr
    ansible -- SSH --> staging
    ansible -- SSH --> nuc
    kubectl -- HTTPS --> k3s_nuc
    main -- "kubernetes/" --> argocd
    argocd -- sync --> k3s_nuc
```

## Highlights

- A single Intel NUC on RHEL 10 runs k3s on embedded etcd, with SELinux enforcing and the restricted Pod Security standard.
- Every change reaches main through a pull request, and a change to `kubernetes/` gets a comment with the Argo CD diff.
- A required lint check runs 7 tools on each pull request and fails on any Secret without SOPS.
- Renovate opens a weekly pull request for each group of pinned versions, and each one passes the same lint check.
- Version 1 ran 9 Docker containers and served 117 films and 10 series.

## Tech stack

| Layer | Tools |
|---|---|
| Host | RHEL 10, Ansible |
| Cluster | k3s |
| Delivery | Argo CD |
| Secrets | SOPS, age, KSOPS |
| CI | GitHub Actions, gitleaks, typos, yamllint, actionlint, zizmor, ansible-lint, kubeconform, argocd-diff-preview, Renovate |

## Project structure

| Folder | Contents |
|---|---|
| [`.github/`](.github/) | Workflows, check scripts and templates |
| [`ansible/`](ansible/) | Host configuration and the k3s install, with inventories for the NUC and the staging VM |
| [`docs/`](docs/) | Architecture, workflow, procedures and ADRs, listed in the [docs index](docs/README.md) |
| [`kubernetes/`](kubernetes/) | Argo CD bootstrap, and a folder per Application that Argo CD syncs |

## Roadmap

| Topic | Status |
|---|---|
| Foundation: ruleset, templates and CI lint | done |
| Host: Ansible configuration and hardening of the NUC | done |
| Repo security: dependency updates, workflow hardening and secret protection | done |
| Cluster: k3s installed by Ansible and managed by Argo CD | done |
| Platform: HTTPS names, remote access and cluster policies | planned |
| Observability: metrics, logs and alerts to the phone | planned |
| Backup and recovery: off-site backups, tested restores and the v2.0.0 release | planned |
| Apps: own app with CI/CD, then self-hosted apps | planned |

## License

MIT, see [LICENSE](LICENSE).
