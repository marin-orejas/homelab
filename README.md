# Homelab

![Status: active](https://img.shields.io/badge/status-active-1a7f37?style=flat-square)
[![License](https://img.shields.io/github/license/marin-orejas/homelab?style=flat-square)](LICENSE)

Single-node k3s homelab on RHEL 10, managed with Ansible, Argo CD, OpenTofu and Prometheus.
The lab runs on an Intel NUC, and the earlier Docker Compose setup stays at [v1.0.0](https://github.com/marin-orejas/homelab/releases/tag/v1.0.0).

![Homelab architecture](docs/images/architecture.svg)

## Highlights

- `nuc-rhel` runs RHEL 10 with CIS Server Level 1 hardening and scored 92.85% (270 passed) on 19 December 2026.
- A rebuild drill on 24 December 2026 restored all 11 applications and PostgreSQL from AWS S3 in 18 min 48 s with no data loss.
- Argo CD reconciles 11 applications from main with self-heal, and pull requests touching `kubernetes/` get an Argo CD diff comment.
- A required lint workflow runs 8 checks on pull requests, blocks unencrypted Secrets and validates OpenTofu, Ansible and Kubernetes manifests.
- CloudNativePG streams PostgreSQL WAL and daily base backups to AWS S3, while Prometheus, Alertmanager and Healthchecks.io send alerts to Telegram.
- Renovate tracks pinned Actions, charts, images, Ansible collections and OpenTofu providers through scheduled pull requests.

## Host and cluster

Ansible configures RHEL 10 on `nuc-rhel` manually from the desktop, with an optional local KVM staging inventory for risky changes.
Design boundaries, CIS exceptions and scan results live in [Architecture](docs/architecture.md) and [Decisions](docs/decisions.md).

| Area | Setup |
|---|---|
| Hardware | Intel NUC with 30 GiB RAM, 240 GB SATA SSD and static IPv4 over Wi-Fi |
| Hardening | CIS Server Level 1 via Ansible, 92.85% OpenSCAP score (270 passed) on 19 December 2026 |
| Maintenance | Unattended `dnf-automatic` updates at 02:00, before the 04:00 database backup |
| Cluster | Single-node k3s on SQLite, SELinux enforcing and restricted Pod Security |
| Networking | Traefik Gateway API with Let's Encrypt wildcard TLS via Cloudflare DNS-01 |
| Remote access | Tailscale subnet route for `192.168.1.10/32`, same HTTPS names with all router ports closed |

## Delivery and CI

Every change reaches main through a signed pull request, and Argo CD reconciles the cluster from `kubernetes/`.
Branch, commit and Renovate rules live in [Workflow](docs/workflow.md).

| Part | Behaviour |
|---|---|
| GitOps | Argo CD manages 11 applications with self-heal, including itself and ApplicationSets |
| Secrets | SOPS and age encrypt Secrets in Git, and KSOPS decrypts them inside Argo CD |
| Pull request lint | 8 checks on pull requests, with conditional ansible-lint and plain-Secret blocking |
| Diff preview | Changes under `kubernetes/` render an Argo CD diff comment on the pull request |
| Supply chain | Pinned action SHAs and image digests, checked by gitleaks and zizmor |
| Updates | Renovate opens scheduled grouped pull requests with a 7-day release wait |

## Observability and backups

kube-prometheus-stack and Loki collect metrics and pod logs, while CloudNativePG ships database backups to AWS S3.
Recovery keys, the restore test and the rebuild drill live in [Recovery](docs/recovery.md).

| Part | Behaviour |
|---|---|
| Metrics and logs | Prometheus, Grafana, Loki and Alloy, with dashboards exported as JSON in Git |
| Alerting | Critical and warning alerts sent to Telegram, grouped by alert name and namespace |
| Dead-man's switch | Prometheus Watchdog pings Healthchecks.io and alerts Telegram if the NUC goes offline |
| Database backups | Barman Cloud Plugin streams WAL and daily base backups to AWS S3 with 30-day expiry |
| Outside resources | OpenTofu manages Cloudflare DNS records, the backup S3 bucket, IAM user and $3 budget alarm |

## Tech stack

| Layer | Tools |
|---|---|
| Host | RHEL 10, Ansible, OpenSCAP |
| Outside resources | OpenTofu, Cloudflare DNS, AWS S3 |
| Cluster and delivery | k3s, Argo CD, Kustomize |
| Network and TLS | Traefik, Gateway API, cert-manager, Let's Encrypt, Tailscale |
| Secrets | SOPS, age, KSOPS |
| Database | PostgreSQL, CloudNativePG, Barman Cloud Plugin |
| Apps | Miniflux |
| Observability | Prometheus, Alertmanager, Grafana, Loki, Alloy, Healthchecks.io, Telegram |
| CI | GitHub Actions, gitleaks, yamllint, actionlint, zizmor, ansible-lint, kubeconform, argocd-diff-preview, Renovate |

## Project structure

| Folder | Contents |
|---|---|
| [`.github/`](.github/) | Workflows, lint scripts and templates |
| [`ansible/`](ansible/) | Host hardening, k3s setup and inventories for `nuc-rhel` and optional `staging-rhel` |
| [`docs/`](docs/) | Architecture, decisions, operational guides and runbook in the [docs index](docs/README.md) |
| [`kubernetes/`](kubernetes/) | Argo CD bootstrap and one folder per synced Application |
| [`tofu/`](tofu/) | Cloudflare DNS records, AWS backup bucket with IAM user and budget alarm |

## Roadmap

| Topic | Status |
|---|---|
| Foundation: ruleset, templates and CI lint | done |
| Host: Ansible configuration and hardening of the NUC | done |
| Repo security: dependency updates, workflow hardening and secret protection | done |
| Cluster: k3s installed by Ansible and managed by Argo CD | done |
| Platform: DNS as code, HTTPS names and remote access | done |
| Delivery and observability: own app through CI and Argo CD, metrics, logs and phone alerts | done |
| Backup and recovery: off-site backups in AWS S3, cluster rebuild drill and v2.0.0 release | done |
| Apps: Miniflux on PostgreSQL, with further self-hosted apps as needs grow | active |

## License

MIT, see [LICENSE](LICENSE).
