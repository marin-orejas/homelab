# Documentation

This index lists every page in `docs/`, grouped by page type.

## Concepts

| Page | Content |
|---|---|
| [Architecture](architecture.md) | Parts of the lab and how they connect |
| [Workflow](workflow.md) | How a change reaches main |

## Procedures

| Page | Content |
|---|---|
| [Installing RHEL on the NUC](procedures/installing-rhel-on-the-nuc.md) | RHEL 10.3 on the NUC, up to the first Ansible run |
| [Creating the staging VM](procedures/creating-the-staging-vm.md) | The KVM VM `staging-rhel` on the desktop, up to the first Ansible run |
| [Scanning the host with OpenSCAP](procedures/scanning-the-host-with-openscap.md) | CIS Server Level 1 scan with the HTML report on the desktop |
| [Running the host playbooks](procedures/running-the-host-playbooks.md) | `site.yml` on the staging VM, then on the NUC, and a second run with `changed=0` |
| [Installing the pre-commit hook](procedures/installing-the-pre-commit-hook.md) | gitleaks hook that scans each commit for secrets and UUIDs |
| [Accessing the cluster from the desktop](procedures/accessing-the-cluster-from-the-desktop.md) | kubectl on the desktop with the k3s kubeconfig from the NUC |
| [Scanning k3s with kube-bench](procedures/scanning-k3s-with-kube-bench.md) | k3s CIS 1.11 scan with the JSON report on the desktop |
| [Bootstrapping the cluster](procedures/bootstrapping-the-cluster.md) | Argo CD installed once with Helm, then managing itself from main |
| [Encrypting a secret with SOPS](procedures/encrypting-a-secret-with-sops.md) | Secret encrypted with age on the desktop, decrypted by KSOPS in Argo CD |
| [Setting up OpenTofu on the desktop](procedures/setting-up-opentofu-on-the-desktop.md) | OpenTofu on the desktop, its Cloudflare token and the state passphrase |
| [Setting up the tailnet](procedures/setting-up-the-tailnet.md) | Tailnet policy, OAuth client and its secret in SOPS, before the first Tailscale run |
| [Setting up the phone alerts](procedures/setting-up-the-phone-alerts.md) | Telegram bot for Alertmanager and the Healthchecks.io check, with their secrets in SOPS |
| [Setting up AWS for OpenTofu](procedures/setting-up-aws-for-opentofu.md) | AWS account, `aws login` on the desktop and the S3 bucket for the encrypted state |
| [Restoring the shortlink database from AWS S3](procedures/restoring-the-shortlink-database-from-aws-s3.md) | Restore drill into a second cluster, with a row check against the running one |
| [Moving the cluster data to its own disk](procedures/moving-the-cluster-data-to-its-own-disk.md) | k3s volumes copied from the system disk to the data disk, with owners and labels kept |

## Runbooks

| Page | Content |
|---|---|
| [Lab heartbeat is missing](runbooks/lab-heartbeat-is-missing.md) | Healthchecks.io gets no ping from the Watchdog alert |
| [shortlink burns its error budget](runbooks/shortlink-burns-its-error-budget.md) | Burn-rate alerts of the shortlink SLO |
| [shortlink database cannot archive its WAL](runbooks/shortlink-database-cannot-archive-its-wal.md) | WAL archive alert of the shortlink database |

## Decisions

| ADR | Decision |
|---|---|
| [0001](adr/0001-manage-the-host-with-ansible.md) | Manage the host with Ansible and RHEL System Roles |
| [0002](adr/0002-apply-cis-in-stages.md) | Apply CIS in stages |
| [0003](adr/0003-catch-secrets-with-push-protection-and-gitleaks.md) | Catch secrets with push protection and gitleaks |
| [0004](adr/0004-use-renovate.md) | Use Renovate |
| [0005](adr/0005-use-k3s.md) | Use k3s |
| [0006](adr/0006-use-embedded-etcd.md) | Use embedded etcd |
| [0007](adr/0007-use-argo-cd-with-applicationsets.md) | Use Argo CD with ApplicationSets |
| [0008](adr/0008-use-sops-with-age.md) | Use SOPS with age |
| [0009](adr/0009-manage-outside-resources-with-opentofu.md) | Manage outside resources with OpenTofu |
| [0010](adr/0010-route-the-lab-with-gateway-api-on-traefik.md) | Route the lab with Gateway API on Traefik |
| [0011](adr/0011-reach-the-lab-through-tailscale.md) | Reach the lab through Tailscale |
| [0012](adr/0012-use-kube-prometheus-stack-and-loki.md) | Use kube-prometheus-stack and Loki |
| [0013](adr/0013-run-postgresql-with-cloudnativepg.md) | Run PostgreSQL with CloudNativePG |
| [0014](adr/0014-deliver-shortlink-by-image-digest.md) | Deliver shortlink by image digest |
| [0015](adr/0015-alert-on-the-shortlink-slo-burn-rate.md) | Alert on the shortlink SLO burn rate |
| [0016](adr/0016-keep-the-state-and-the-backups-in-aws-s3.md) | Keep the state and the backups in AWS S3 |
| [0017](adr/0017-back-up-postgresql-with-the-barman-cloud-plugin.md) | Back up PostgreSQL with the Barman Cloud Plugin |
