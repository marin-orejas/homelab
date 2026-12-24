# Decisions

This page records the active architectural decisions of the lab and their trade-offs.

## Manage the host with Ansible and RHEL System Roles

- Ansible configures the host from the desktop over SSH using `fedora.linux_system_roles`, with own roles only where none exists.
- It uses my own user with a manual sudo password, so a stolen SSH key gives no root access.
- Puppet and Salt need an agent or server, and shell scripts are hard to run twice without side effects.
- CIS Server Level 1 rules were proved on a staging VM, and `ansible/inventory/staging/` remains optional.

## Run single-node k3s on RHEL

- The `k3s` role installs a pinned k3s release on its embedded SQLite datastore with bundled flannel, Traefik, ServiceLB and local-path storage.
- Embedded etcd adds quorum overhead with no benefit on a single node, so SQLite keeps the datastore minimal.
- kubeadm adds separate runtime and network setup, while Talos replaces RHEL and drops the host hardening baseline.
- `system-upgrade-controller` is not used because Ansible already owns the binary and draining a single node adds nothing.
- Bundled parts cut work, but each k3s release fixes their versions and `k3s-selinux` for EL10 uses testing releases.

## Sync the cluster with Argo CD and ApplicationSets

- Argo CD syncs the cluster from `kubernetes/` on main and manages itself. Git directory ApplicationSets turn each folder under `infrastructure/` and `apps/` into an Application.
- Argo CD was chosen over Flux for its web UI showing sync state and diffs.
- Self-heal reverts manual cluster edits, so Git stays the single source of truth.
- A broken Argo CD change can stop self-sync and require a manual Helm fix.

## Keep secrets encrypted with SOPS and age

- Secrets sit in Git encrypted with SOPS and an age key, and KSOPS decrypts them inside Argo CD.
- Sealed Secrets cannot be edited on the desktop. External Secrets Operator and Vault add another server to run and back up.
- GitHub push protection and gitleaks in the pre-commit hook and required lint check keep plain secrets and UUIDs out of main.
- Losing the age private key loses every encrypted secret, and rotating it requires re-encrypting every SOPS file.

## Route HTTPS with Gateway API on Traefik and DNS-01

- The bundled Traefik routes every service through a single Gateway with a wildcard certificate from Let's Encrypt.
- Gateway API replaces the Ingress API, and DNS-01 through Cloudflare validates the domain without opening router ports.
- Each new service needs only an HTTPRoute, and browsers trust the names without a private CA.
- The cluster holds a Cloudflare API token with DNS edit access on the zone.

## Reach the lab through Tailscale

- `nuc-rhel` joins a Tailscale tailnet and advertises `192.168.1.10/32` as a subnet route using an OAuth client secret in SOPS.
- Port forwarding exposes admin logins to the internet. Cloudflare Tunnel ends TLS at Cloudflare and needs Cloudflare Access per name.
- The same names and wildcard certificate work on the LAN and away from home with all router ports closed.
- Each client needs the Tailscale app, and the tailnet policy lives outside Git in the Tailscale console.

## Collect metrics and logs with kube-prometheus-stack and Loki

- kube-prometheus-stack runs Prometheus, Alertmanager and Grafana, while Alloy ships pod logs to Loki.
- VictoriaMetrics adds a second stack next to standard Prometheus objects. Elasticsearch needs several GB of RAM for full-text indexing.
- Prometheus picks up chart ServiceMonitor and PodMonitor objects on its own. Grafana shows metrics and logs side by side.
- Loki indexes only labels, so full-text searches over many days are slow.

## Run PostgreSQL with CloudNativePG and Barman Cloud Plugin

- CloudNativePG runs a single-instance `Cluster` next to each app. The Barman Cloud Plugin streams WAL and daily base backups to AWS S3.
- A hand-written StatefulSet needs custom scripts, and RDS adds monthly cost outside Git. A `pg_dump` CronJob gives no point-in-time recovery.
- CloudNativePG deprecated built-in `barmanObjectStore` backups in 1.26. The plugin keeps the `minimal` PostgreSQL image instead of deprecated `system` images.
- A single node provides no high availability, and broken operator upgrades affect every database at once.

## Manage outside resources with OpenTofu on AWS S3 and Cloudflare

- OpenTofu manages Cloudflare DNS records and the AWS backup bucket from the desktop, with encrypted state in AWS S3 in `eu-north-1`.
- Terraform switched to the BUSL licence in 2023, and the Barman Cloud Plugin documents AWS S3 rather than Cloudflare R2.
- The domain stays on Cloudflare Registrar with its nameservers. AWS holds all off-site storage under a single Builder ID with short-lived `aws login` credentials.
- The state bucket stays outside code, and plans run on the desktop rather than CI. Losing the state passphrase loses the state.

## Update pinned versions with Renovate and digest delivery

- Renovate updates pinned Actions, images, Helm charts, Ansible collections and OpenTofu providers, while Dependabot stays limited to security alerts.
- Dependabot lacks regex managers and cannot track Argo CD Applications, Kustomize or custom version lines.
- shortlink pins its `main` image by digest, and Renovate automerges new digests after lint passes. This avoids semver releases and an Image Updater controller.
- The Mend app has write access to open pull requests. shortlink updates wait for Renovate runs rather than image pushes.
