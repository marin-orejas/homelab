# Architecture

This page shows the parts of the lab and how they connect. Ansible configures the host and k3s from the desktop, OpenTofu manages the DNS zone, and Argo CD syncs everything inside the cluster from main.

```mermaid
flowchart LR
    main["GitHub: main"]
    cloudflare["Cloudflare: DNS zone"]
    aws["AWS: S3 state and backup buckets"]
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
        grafana["Grafana, Prometheus, Loki"]
        shortlink["shortlink, PostgreSQL"]
    end
    lan["LAN client"] -- "HTTPS *.lab" --> traefik
    remote["Tailscale client"] -- "HTTPS *.lab over Tailscale" --> traefik
    traefik --> argocd
    traefik --> grafana
    traefik --> shortlink
    ansible -- SSH --> staging
    ansible -- SSH --> nuc
    kubectl -- HTTPS --> k3s_nuc
    main -- "kubernetes/" --> argocd
    argocd -- sync --> k3s_nuc
    tofu -- HTTPS --> cloudflare
    tofu -- HTTPS --> aws
```

## Hosts

| Part | `nuc-rhel` | `staging-rhel` |
|---|---|---|
| Machine | NUC | KVM VM on the desktop, 2 vCPU, 4 GiB RAM |
| OS | RHEL 10 | RHEL 10 |
| Network | Wi-Fi, static address `192.168.1.10` | libvirt NAT network `default`, DHCP |
| Cluster data | Kingston A400 240 GB SATA SSD, XFS on `/var/lib/rancher/k3s/storage` | 10 GiB virtual disk, XFS on the same path |

Every host change runs on `staging-rhel` first, then on `nuc-rhel`, as [Running the host playbooks](procedures/running-the-host-playbooks.md) shows. The hand steps before Ansible are in [Installing RHEL on the NUC](procedures/installing-rhel-on-the-nuc.md) and [Creating the staging VM](procedures/creating-the-staging-vm.md).

## Host access

- sshd accepts only key login and refuses root. The System Role `sshd` writes its drop-in so that it sorts before `50-redhat.conf`, because sshd keeps the first value it reads.
- firewalld allows only SSH. Cockpit is closed because the lab does not use it, and `dhcpv6-client` because the home network gives no DHCPv6 data.

## Host baseline

- The crypto policy is `DEFAULT` with the CIS modules that remove SHA-1, weak MACs and weak SSH ciphers. It is not `FUTURE`, because `FUTURE` refuses RSA keys shorter than 3072 bits.
- yggdrasil is off, so the Red Hat console cannot run playbooks on the host. The host stays registered, and Red Hat Lightspeed still gets its data.

## Updates

dnf-automatic installs security updates every night and reboots the host only when an updated package needs it, for example the kernel. No System Role covers dnf-automatic, so the own role `dnf_automatic` sets it up.

`dnf-automatic.timer` starts the nightly run. Starting `dnf-automatic.service` by hand installs updates at once and can reboot the host.

## CIS hardening

The role `ansible-lockdown/RHEL10-CIS` applies the Level 1 Server rules of the CIS RHEL 10 benchmark v1.0.1 in the stages from [ADR 0002](adr/0002-apply-cis-in-stages.md). The second stage adds the rules that the role marks as highly disruptive, which change PAM, existing accounts and home folders.

- The role selects Level 2 rules only by tag, so `ansible.cfg` skips the tag `level2-server`. A `--skip-tags` option on the command line replaces that list, and the run then applies Level 2 too.
- The CIS role sets the crypto policy, because only it creates the CIS policy modules. The System Role `crypto_policies` is not used.
- auditd rotates its logs, against rule 6.3.2.2. With every log kept, a full disk halts the only node.
- sshd logs at `VERBOSE`, so each login records the fingerprint of the key it used.
- After 5 wrong sudo passwords, faillock locks the account for 15 min, and Ansible runs fail until then. SSH with the key still works.
- Each password expires after 365 days, and the next SSH login then asks for a new one.
- The admin account on `nuc-rhel` had no password change date, so its password never expired. `cis.yml` sets the date when it is missing.
- sshd ends a session after a single missed keepalive, because the scan accepts only `ClientAliveCountMax 1`.
- The umask is `027`, not the role default `0027`, because the scan reads only the first 3 digits.
- RHEL sets umask `022` in `/etc/bashrc` for shells that start with umask 0. The scan fails that line, so `cis.yml` changes it to `027`.
- Rule 7.1.12 only reports files without a known owner and skips the volumes in `/var/lib/rancher/k3s/storage/`. The role default gives such files to root, which locked PostgreSQL out of its data on 14 December 2026.

These rules are off:

| Rule | Reason |
|---|---|
| 2.3.2, 2.3.3 | The System Role `timesync` owns the chrony files and runs chronyd as the `chrony` user |
| 3.1.2 | The rule switches off the Wi-Fi, the only network link of `nuc-rhel` |
| 3.3.1.1 to 3.3.1.3 | k3s routes pod traffic through the host, so IPv4 forwarding stays on |
| 5.4.3.2 | The scan accepts the shell timeout only as `typeset -xr` or `declare -xr`, so `cis.yml` writes it in that form |
| 6.2.1.3, 6.2.2.2 to 6.2.2.4 | The System Role `journald` owns the journald config, with compression, persistent storage, a 1,024 MB limit and no forwarding to syslog |
| 7.1.11 | kubelet keeps the termination log of each pod world-writable and creates it again at each pod start |

## CIS scores

OpenSCAP measured `nuc-rhel` against the CIS Server Level 1 profile from `scap-security-guide` 0.1.82, before and after each stage.

| Result | Baseline, 29 November 2026 | Stage 1, 2 December 2026 | Stage 2, 3 December 2026 |
|---|---|---|---|
| Score | 77.05% | 92.99% | 93.97% |
| Rules passed | 176 | 264 | 281 |
| Rules failed | 116 | 29 | 12 |
| Rules not applicable | 32 | 31 | 31 |

The score uses the default XCCDF model, so it is not the share of passed rules. [Scanning the host with OpenSCAP](procedures/scanning-the-host-with-openscap.md) shows how to run the scan.

These rules still fail after stage 2:

| CIS rule | OpenSCAP rules | Reason |
|---|---|---|
| 1.1.2.1.1 | `partition_for_tmp` | `/tmp` sits on the root file system, and the role only reports it |
| 1.4.1 | `grub2_password` | The role sets a boot loader password only when asked, and `cis.yml` does not ask |
| 3.3.1.2, 3.3.1.3 | `sysctl_net_ipv4_conf_all_forwarding`, `sysctl_net_ipv4_conf_default_forwarding` | Rules off, see [CIS hardening](#cis-hardening) |
| 5.4.2.4 | `ensure_root_password_configured` | root is locked, which the benchmark accepts, but the scan wants a root password |
| 6.2.2.1.3 | `service_systemd-journal-upload_enabled` | No log server exists to receive the journal |
| 6.2.3.4 | `rsyslog_filecreatemode` | Logs go through journald, so the role skips the rsyslog rules |
| 7.1.11 | `dir_perms_world_writable_sticky_bits`, `file_permissions_unauthorized_world_writable` | Rule off, see [CIS hardening](#cis-hardening) |
| 7.1.12 | `no_files_or_dirs_ungroupowned`, `no_files_or_dirs_unowned_by_user` | Files in the container image layers under `/var/lib/rancher/k3s/agent/containerd/` and in the volumes under `/var/lib/rancher/k3s/storage/` keep the user and group IDs of their images and pods, and only `cis.yml` skips these paths |
| 7.2.9 | `file_permission_user_init_files` | The benchmark allows mode 644 for dot files in home folders, and the scan wants 740 or less |

kube-bench v0.17.0 measured both hosts against the benchmark `k3s-cis-1.11` on 2 December 2026, with 82 checks passed and none failed. The 36 warnings are manual checks that kube-bench cannot score, such as RBAC and NetworkPolicy reviews. [Scanning k3s with kube-bench](procedures/scanning-k3s-with-kube-bench.md) shows how to run the scan.

## k3s

Each host runs a single-node k3s cluster on embedded etcd, with SELinux enforcing. The own role `k3s` installs the pinned version, see [ADR 0005](adr/0005-use-k3s.md) and [ADR 0006](adr/0006-use-embedded-etcd.md).

- The installer comes from the tag of the pinned version. It checks the k3s binary against the SHA-256 sum of the same release.
- The installer would pick the el9 SELinux policy, so it skips the policy RPM. The role installs the el10 RPM from a `k3s-selinux` testing release.
- The Rancher testing key signs that RPM, and the role checks the key by its fingerprint. The key expires on 24 June 2028.
- The installer labels the binary for SELinux only when it installs the policy RPM itself. The role sets the label, then starts k3s, because systemd cannot run the binary without it.
- A new pinned version reruns the installer, which replaces the binary but does not restart k3s. The role labels the new binary first and restarts k3s after it.
- `nuc-rhel` pins its node IP to `192.168.1.10`, because a plugged cable changes the default route. `staging-rhel` uses its DHCP address.
- firewalld opens the API port to the LAN. The pod and service ranges sit in the `trusted` zone, or firewalld drops the traffic between pods and to the cluster DNS.
- Ports 80 and 443 reach Traefik without a firewalld rule. ServiceLB forwards them to the pod with DNAT, and firewalld accepts such traffic with its default `StrictForwardPorts=no`.
- kubectl on the desktop reaches only `nuc-rhel`, as [Accessing the cluster from the desktop](procedures/accessing-the-cluster-from-the-desktop.md) shows. On `staging-rhel`, `k3s kubectl` runs on the VM itself.
- k3s runs on IPv4 only, because the home network gives no global IPv6 address.
- The role raises the inotify limits per user to the values the [kind known issues](https://kind.sigs.k8s.io/docs/user/known-issues/#pod-errors-due-to-too-many-open-files) advise. RHEL allows 128 instances, and `nuc-rhel` ran out of them on 14 December 2026.
- The pods used about 3.8 GiB of the 30 GiB on `nuc-rhel` on 11 December 2026: `monitoring` 2.2 GiB, `argocd` 0.8 GiB, and each other namespace less than 0.4 GiB.

## k3s hardening

The role applies the [k3s hardening guide](https://docs.k3s.io/security/hardening-guide) for v1.29 and newer.

- The kubelet refuses to start when 4 kernel parameters differ from its defaults. The role sets them in `/etc/sysctl.d/90-kubelet.conf` before k3s starts.
- Pod Security enforces `restricted` in every namespace except `kube-system`, where the bundled parts run, and `monitoring`, see [Monitoring](#monitoring). A pod that runs as root or keeps its capabilities is rejected.
- The audit log records every API request at the `Metadata` level, so request bodies and Secret values stay out of it. It keeps 10 files of 100 MB for 30 days, in a folder with mode `700`.
- Secrets are encrypted with AES-CBC in etcd and its snapshots. The key sits on the node, so the encryption protects the snapshots, not a node where someone has root.
- EventRateLimit caps Events per namespace and per user, with the example limits from the Kubernetes docs.
- The admission and audit configs sit in `/etc/rancher/k3s/` next to `config.yaml`, not in `/var/lib/rancher/k3s/server/` as in the guide. `/etc` holds the config, and `/var/lib` holds the k3s state.

## Argo CD

Argo CD syncs every object in the cluster from `kubernetes/` on main and manages itself, see [ADR 0007](adr/0007-use-argo-cd-with-applicationsets.md). Its single install by hand is in [Bootstrapping the cluster](procedures/bootstrapping-the-cluster.md).

- Argo CD runs only on `nuc-rhel`, so every app runs once. `staging-rhel` tests only the host roles.
- The root app reads the files at the top of `kubernetes/bootstrap/`: Argo CD itself, cert-manager, kube-prometheus-stack, Loki, Alloy, CloudNativePG, the AppProjects and the ApplicationSets.
- Each folder under `kubernetes/infrastructure/` and `kubernetes/apps/` becomes an Application with the folder's name, in a namespace of the same name.
- Each app of the 2 ApplicationSets retries a failed sync 5 times, up to 5 min apart. An app that needs the CRDs or the namespace of another app syncs once they exist.
- Self-heal undoes a change by hand. A folder removed from main takes its Application and its objects with it.
- The root app and Argo CD itself keep their objects when their Application goes, so a wrong change in `kubernetes/bootstrap/` cannot delete Argo CD.
- Argo CD does not prune its own objects, so a chart upgrade never deletes a part it needs to sync. A part that a new chart drops shows as `OutOfSync` and is deleted by hand.
- The `infrastructure` project may create cluster-wide objects such as CRDs. The `apps` project may create only namespaced objects and its own namespace.
- The UI is at `https://argocd.lab.makilele.com` on the LAN, with the admin login and no SSO.
- `podinfo` in `kubernetes/infrastructure/` is a test service that proves the generator, self-heal and SOPS decryption.
- The repo server decrypts SOPS files with KSOPS when it builds a folder with kustomize, see [ADR 0008](adr/0008-use-sops-with-age.md). It reads the age key from the Secret `sops-age`, the only Secret created by hand at the bootstrap.

## Certificates

cert-manager issues a single wildcard certificate for every name under the lab subdomain, from Let's Encrypt. The issuer and the certificate are in `kubernetes/infrastructure/gateway/`.

- Let's Encrypt checks the name with a DNS-01 challenge, a TXT record that cert-manager writes in the Cloudflare zone. HTTP-01 cannot work, because no port of the lab is open to the internet.
- The token for the challenge has DNS Edit and Zone Read on the zone only, apart from the OpenTofu token. It sits in Git encrypted with SOPS, in the `cert-manager` namespace, where the ClusterIssuer reads it.
- cert-manager renews the certificate 30 days before it expires.
- The ACME account has no e-mail address, because Let's Encrypt no longer sends expiry e-mails.

## Gateway

The bundled Traefik routes every name under the lab subdomain through a single Gateway, see [ADR 0010](adr/0010-route-the-lab-with-gateway-api-on-traefik.md). Its objects are in `kubernetes/infrastructure/gateway/`.

- ServiceLB publishes Traefik on ports 80 and 443 of the node. The Gateway listeners use the Traefik ports behind them, 8000 and 8443.
- The Gateway ends TLS with the wildcard certificate. An HTTPRoute from any namespace may attach to its HTTPS listener.
- HTTP answers every request with a redirect to HTTPS.
- A HelmChartConfig turns on the Gateway API provider of Traefik and turns off the default Gateway of its chart.
- A second HelmChartConfig turns off `forceConflicts` for the bundled `gateway-api-crd` chart. With it on, the chart upgrade in k3s 1.37.3 fails every few seconds, see [k3s issue 15100](https://github.com/k3s-io/k3s/issues/15100).
- The Argo CD server runs without TLS, because the Gateway ends it.

## Remote access

Tailscale reaches the lab from away from home with no open port, see [ADR 0011](adr/0011-reach-the-lab-through-tailscale.md). The role `tailscale` joins only `nuc-rhel` to the tailnet, after the hand steps in [Setting up the tailnet](procedures/setting-up-the-tailnet.md).

- The NUC advertises its own address `192.168.1.10/32` as a subnet route, so the lab names and their certificate work unchanged over Tailscale.
- The tailnet policy approves the route of a `tag:lab` device on its own. A tagged device has no key expiry.
- firewalld needs no change. Traffic from the tailnet reaches Traefik the same way as traffic from the LAN.
- The staging VM stays out of the tailnet, because it needs no remote access.
- Firefox drops private addresses from DNS over HTTPS answers, so each client has `lab.makilele.com` as an exception.

## Monitoring

kube-prometheus-stack runs Prometheus, Grafana and the Prometheus Operator in the `monitoring` namespace, see [ADR 0012](adr/0012-use-kube-prometheus-stack-and-loki.md). Loki and Alloy run in the same namespace, and each chart has its values in `kubernetes/bootstrap/<app>/values.yaml`.

- k3s runs all control-plane parts in a single process, so the API server and kubelet targets carry the metrics of every part.
- The chart's own targets for the scheduler, controller manager, kube-proxy and etcd are off, with their rules and dashboards.
- Prometheus picks up every ServiceMonitor, PodMonitor and PrometheusRule in the cluster, not only the ones with the chart's `release` label.
- Prometheus keeps 30 days of data, at most 8 GB, for the 30-day SLO window. local-path does not enforce the 10 GiB of its volume, so `retentionSize` is the real limit.
- node-exporter reads the host through its network, processes and file system. Pod Security allows that only at `privileged`, so the `monitoring` namespace has that level.
- Alertmanager sends each alert to a Telegram bot, with the bot token and chat ID as files from the SOPS Secret `alertmanager-telegram`. The bot is set up as [Setting up the phone alerts](procedures/setting-up-the-phone-alerts.md) says.
- The Watchdog alert fires all the time on purpose. Alertmanager sends it every minute to the Healthchecks.io ping URL from the SOPS Secret `alertmanager-healthchecks`, and Healthchecks.io warns over Telegram after 6 minutes without a ping.
- Stopping the k3s service leaves the pods running, so the pings stop only with `k3s-killall.sh` or a NUC outage.
- The InfoInhibitor alert goes to no receiver, because it only mutes info alerts.
- Alertmanager keeps no volume, so a silence is lost at a restart.
- Loki runs as a single process with no cache, gateway or canary. It keeps the logs of every pod for 7 days on a 10 GiB local-path volume.
- Alloy reads the pod logs through the Kubernetes API, so it needs no host access. It labels each line with `namespace`, `pod` and `container`.
- Grafana is at `https://grafana.lab.makilele.com`, with the admin login from the SOPS Secret `grafana-admin`. It keeps no state, so a change in its UI is lost at the next restart.
- Grafana reads Loki as a second data source with the fixed uid `loki`, so a dashboard in Git can point to it.
- Grafana loads every ConfigMap with the label `grafana_dashboard: "1"`, from any namespace. The dashboards are JSON files in `kubernetes/infrastructure/monitoring/dashboards/`, and Kustomize packs them into a single ConfigMap.
- Grafana cannot save a dashboard from Git. A change is made in the UI, and the JSON from its export replaces the file in Git.

## Databases

The CloudNativePG operator runs PostgreSQL for the apps, see [ADR 0013](adr/0013-run-postgresql-with-cloudnativepg.md). It runs in the `cnpg-system` namespace and watches `Cluster` objects in every namespace.

- The chart version is pinned in `kubernetes/bootstrap/cloudnative-pg.yaml`, and Renovate opens a PR for each new version.
- The `Cluster` CRD is larger than the 262 KB limit of a client-side apply, so the app syncs with server-side apply.
- Prometheus reads the operator metrics through the PodMonitor of the chart.
- Grafana loads the CloudNativePG dashboard of the chart from a ConfigMap in `cnpg-system`.
- The Barman Cloud Plugin runs next to the operator in `cnpg-system`, see [ADR 0017](adr/0017-back-up-postgresql-with-the-barman-cloud-plugin.md). It gets the TLS certificates for its gRPC link with the operator from cert-manager.
- Each database sends its WAL and a daily base backup to the backup bucket through its own `ObjectStore`. The IAM key for the bucket sits in a SOPS Secret next to it.
- Each app keeps its `Cluster` and PodMonitor in its folder under `kubernetes/apps/`, so the database comes and goes with the app.
- A cluster runs a single instance, because a second one on the same node adds no protection from a node failure.
- The image is a `minimal` one pinned by digest, because the `system` images are deprecated.
- Each app has its own PodMonitor, because the `enablePodMonitor` field of a `Cluster` is deprecated.
- The operator creates the Secret `shortlink-db-app` with the login of the app user, so no database password goes into SOPS.

## shortlink

shortlink is my own URL shortener in Go, with its code and image build in the repo `marin-orejas/shortlink`. Its objects are in `kubernetes/apps/shortlink/`, next to its database.

- The API is at `https://shortlink.lab.makilele.com`. `POST /api/links` returns a code, and `GET /<code>` redirects to its URL.
- The Deployment pins the `main` tag of `ghcr.io/marin-orejas/shortlink` by digest, so a new image runs only after a commit here changes the digest, see [ADR 0014](adr/0014-deliver-shortlink-by-image-digest.md).
- Renovate checks the digest at any time, outside its weekly schedule. Its pull request merges on its own once the lint check passes.
- The app reads its database login from the key `uri` of the Secret `shortlink-db-app`.
- `/healthz` serves both probes and never checks the database. A database outage then shows as 5xx answers of the app, not as a pod that leaves the Service.
- The app runs as UID 65532 with a read-only root file system and no service account token, because it needs no disk and no Kubernetes API.
- Prometheus reads `/metrics` through a ServiceMonitor.
- A PrometheusRule records the error ratio of shortlink and alerts when it burns the error budget too fast, see [ADR 0015](adr/0015-alert-on-the-shortlink-slo-burn-rate.md). The Grafana dashboard `shortlink SLO` shows the budget left and the burn rate.
- A default-deny NetworkPolicy blocks all traffic in the `shortlink` namespace, and k3s enforces it with its built-in policy controller.
- The app takes traffic only from Traefik and Prometheus, and it reaches only DNS and its database.
- Every database cluster in the namespace, a restored one too, takes traffic from the app, from the CloudNativePG operator on its status port and from Prometheus. It reaches the API server, DNS and AWS S3.
- AWS S3 has no fixed addresses and a NetworkPolicy cannot match a host name, so a database may reach any public address on port 443.

## Outside resources

OpenTofu manages the Cloudflare DNS zone and the AWS backup bucket from the desktop, see [ADR 0016](adr/0016-keep-the-state-and-the-backups-in-aws-s3.md). Its state sits encrypted in its own S3 bucket in AWS, set up as [Setting up AWS for OpenTofu](procedures/setting-up-aws-for-opentofu.md) shows.

- Every name under the lab subdomain points to `192.168.1.10`, so the LAN needs no DNS server of its own. This works only because the router does not drop private addresses in public answers.
- The domain sends no mail, so its records tell other mail servers to refuse mail that claims to come from it.
- The zone has DNSSEC, so OpenTofu refuses to destroy it. A new zone would need a new DS record at the registrar.
- Backups in the bucket expire after 30 days, so the bucket stops growing. Their old versions stay 30 days longer, so an overwritten or deleted backup can still be restored.
- The backup bucket has its own IAM user for the cluster, which can only write, read and list that bucket. Without a delete right, a stolen key cannot erase the backups.
- A monthly AWS budget sends an e-mail before the cost grows. It counts the cost without the credits, so the warning comes before the credits run out.
