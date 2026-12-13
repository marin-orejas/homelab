# Homelab

![Status: in progress](https://img.shields.io/badge/status-in%20progress-bf8700?style=flat-square)
[![License](https://img.shields.io/github/license/marin-orejas/homelab?style=flat-square)](LICENSE)

Single-node k3s lab on an Intel NUC, run with Ansible, Argo CD and pull requests to a protected main branch.
Version 2 is in progress, and version 1, a Docker Compose media server, is kept at the [v1.0.0 release](https://github.com/marin-orejas/homelab/releases/tag/v1.0.0).

```mermaid
flowchart LR
    subgraph github["GitHub"]
        renovate["Renovate"] -- "weekly PR, shortlink digest PR" --> pr["Pull request"]
        pr -- "lint check, Argo CD diff, squash merge" --> main["main"]
    end
    subgraph desktop["Fedora desktop"]
        ansible["Ansible"]
        kubectl["kubectl"]
        tofu["OpenTofu"]
        subgraph staging["staging-rhel: KVM VM, RHEL 10"]
            k3s_staging["k3s"]
        end
    end
    subgraph nuc["nuc-rhel: NUC, RHEL 10"]
        k3s_nuc["k3s"]
        argocd["Argo CD"]
        traefik["Traefik Gateway"]
        shortlink["shortlink, PostgreSQL"]
    end
    cloudflare["Cloudflare: DNS zone"]
    aws["AWS: S3 state and backup buckets"]
    lan["LAN client"] -- "HTTPS *.lab" --> traefik
    traefik --> argocd
    traefik --> shortlink
    desktop -- PR --> pr
    ansible -- SSH --> staging
    ansible -- SSH --> nuc
    kubectl -- HTTPS --> k3s_nuc
    tofu -- HTTPS --> cloudflare
    tofu -- HTTPS --> aws
    main -- "kubernetes/" --> argocd
    argocd -- sync --> k3s_nuc
```

## Highlights

- A single Intel NUC on RHEL 10 runs k3s on embedded etcd, with SELinux enforcing and the restricted Pod Security standard.
- Every change reaches main through a pull request, and a change to `kubernetes/` gets a comment with the Argo CD diff.
- A required lint check runs 7 tools on each pull request and fails on any Secret without SOPS.
- Renovate opens a weekly pull request for each group of pinned versions, and each one passes the same lint check.
- A merge in the shortlink repo reaches the cluster with no manual step, because Renovate merges each new image digest after lint.
- Version 1 ran 9 Docker containers and served 117 films and 10 series.

## Tech stack

| Layer | Tools |
|---|---|
| Host | RHEL 10, Ansible |
| Outside resources | OpenTofu, Cloudflare DNS, AWS S3 |
| Cluster and delivery | k3s, Argo CD |
| Network and TLS | Traefik, Gateway API, cert-manager, Let's Encrypt, Tailscale |
| Secrets | SOPS, age, KSOPS |
| Database | PostgreSQL, CloudNativePG, Barman Cloud Plugin |
| Observability | Prometheus, Alertmanager, Grafana, Loki, Alloy, Healthchecks.io, Telegram |
| CI | GitHub Actions, gitleaks, yamllint, actionlint, zizmor, ansible-lint, kubeconform, argocd-diff-preview, Renovate |

## Project structure

| Folder | Contents |
|---|---|
| [`.github/`](.github/) | Workflows, check scripts and templates |
| [`ansible/`](ansible/) | Host configuration and the k3s install, with inventories for the NUC and the staging VM |
| [`docs/`](docs/) | Architecture, workflow, procedures and ADRs, listed in the [docs index](docs/README.md) |
| [`kubernetes/`](kubernetes/) | Argo CD bootstrap, and a folder per Application that Argo CD syncs |
| [`tofu/`](tofu/) | The Cloudflare DNS zone, the AWS backup bucket with its IAM user, and the budget alarm |

## Roadmap

| Topic | Status |
|---|---|
| Foundation: ruleset, templates and CI lint | done |
| Host: Ansible configuration and hardening of the NUC | done |
| Repo security: dependency updates, workflow hardening and secret protection | done |
| Cluster: k3s installed by Ansible and managed by Argo CD | done |
| Platform: DNS as code, HTTPS names and remote access | done |
| Delivery and observability: own app through CI and Argo CD, metrics, logs and phone alerts | done |
| Backup and recovery: off-site backups in AWS S3, a rebuild from an empty disk and the v2.0.0 release | planned |
| Apps: self-hosted apps, one at a time | planned |

## License

MIT, see [LICENSE](LICENSE).
