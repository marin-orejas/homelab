# Architecture

This page covers the design boundaries, exceptions and measured results that the code cannot show. Exact settings live in `ansible/`, `kubernetes/` and `tofu/`.

## Hosts and network

| Part | `nuc-rhel` | `staging-rhel` |
|---|---|---|
| Machine | Intel NUC, 30 GiB RAM | KVM VM on the desktop, 2 vCPU, 4 GiB RAM |
| OS | RHEL 10 | RHEL 10 |
| Network | Wi-Fi, static `192.168.1.10` | libvirt NAT network `default`, DHCP |
| Cluster data | Kingston A400 240 GB SATA SSD | 10 GiB virtual disk |

- `nuc-rhel` pins `node-ip` to `192.168.1.10` because a plugged cable changes the default route.
- The lab runs on IPv4 only because the home network gives no global IPv6 address.
- Public DNS points `*.lab.makilele.com` to `192.168.1.10`, so the LAN needs no local DNS server. This works because the router does not drop private addresses in public answers.
- `nuc-rhel` joins Tailscale with `--accept-dns=false`. CoreDNS forwards queries to `/etc/resolv.conf`, and IPv4-only pods fail when Tailscale adds its IPv6 DNS server `fd7a:115c:a1e0::53`.
- Firefox drops private addresses from DNS over HTTPS answers, so clients add `lab.makilele.com` as an exception. On Android 17, the browser also needs the "Nearby devices" permission on home Wi-Fi.

## Host hardening and CIS

- The `sshd` drop-in sorts before `50-redhat.conf` because sshd keeps the first value it reads.
- The crypto policy stays `DEFAULT` with CIS modules rather than `FUTURE`, because `FUTURE` refuses RSA keys shorter than 3072 bits.
- `yggdrasil` stays off so the Red Hat console cannot run playbooks on the host, while Red Hat Lightspeed still receives analytics.
- `dnf-automatic` runs at 02:00 so updates and reboots finish before the 04:00 database backup, even with the 60 min random delay.
- `dnf-automatic.timer` sets `Persistent=true`, so a host that was off catches up right after boot and can reboot mid-playbook.
- `ansible.cfg` skips `level2-server` by tag. Passing `--skip-tags` on the command line replaces that list and applies Level 2 rules too.
- After 5 wrong sudo passwords, faillock locks the account for 15 min, though SSH key login still works.
- Passwords expire after 365 days, and the CIS role locks the account 30 days later, including SSH key login. `cis.yml` sets a change date when `/etc/shadow` has none.
- Rule 7.1.12 only reports unowned files instead of giving them to root, which locked PostgreSQL out of its data on 14 December 2026.

These CIS rules stay off in `ansible/playbooks/cis.yml`:

| Rule | Reason |
|---|---|
| 2.3.2, 2.3.3 | The System Role `timesync` owns the chrony config and user |
| 3.1.2 | Disables Wi-Fi, the only network link of `nuc-rhel` |
| 3.3.1.1 to 3.3.1.3 | k3s routes pod traffic through the host and needs IPv4 forwarding |
| 4.1.4 | Sets active zones to `DROP`, which breaks the `trusted` zone for pod and service ranges |
| 6.1.1 to 6.1.3 | AIDE hung for 6 h 19 min in `pcre2_match` on `nuc-rhel`, and nobody reads its reports |
| 6.2.1.3, 6.2.2.2 to 6.2.2.4 | The System Role `journald` owns the journald config |
| 6.2.2.1.1 to 6.2.2.1.3 | No remote log server exists, and the role default points `systemd-journal-upload` at an example IP |
| 7.1.11 | kubelet recreates world-writable pod termination logs at every start |

## CIS scan results

OpenSCAP measured both hosts against the CIS Server Level 1 profile from `scap-security-guide` 0.1.83 on 19 December 2026. The score uses the default XCCDF weighting, not the share of passed rules.

| Host | Score | Passed | Failed |
|---|---|---|---|
| `nuc-rhel` | 92.85% | 270 | 22 |
| `staging-rhel` | 89.52% | 268 | 24 |

The 2 extra failures on `staging-rhel` come from `nfs-utils` and `rpcbind`, which the KVM image installs with their services stopped. These rule groups fail on `nuc-rhel`:

| CIS rule | Reason |
|---|---|
| 1.1.2.1.1 | `/tmp` sits on the root file system, and the role only reports it |
| 1.4.1 | `cis.yml` sets no GRUB password |
| 3.3.1.2, 3.3.1.3 | IPv4 forwarding stays on for k3s |
| 5.1.7 | The scanner wants `ClientAliveCountMax 1`, which drops SSH over Wi-Fi; the role keeps 3 |
| 5.3.1.3 | `scap-security-guide` 0.1.83 expects `pam_pwquality` as `required`, while the role writes `requisite` |
| 5.4.2.4 | root is locked, which the benchmark allows, but the scanner wants a root password |
| 5.4.3.2 | The scanner accepts `TMOUT` only as `typeset -xr` or `declare -xr`, not the role format |
| 5.4.3.3 | The scanner reads 3 digits of umask instead of `0027`, and rejects `umask 022` in `/etc/bashrc` |
| 6.1.1 to 6.1.3 | AIDE is off by decision (4 rules) |
| 6.2.2.1.1 | `systemd-journal-remote` is not installed by decision |
| 6.2.3.4 | Logs stay in journald, so the role skips rsyslog |
| 7.1.11 | World-writable termination logs from kubelet (2 rules) |
| 7.1.12 | Container layers and volumes keep pod UIDs and GIDs, and only `cis.yml` skips those paths (2 rules) |
| 7.2.9 | The benchmark allows mode `644` on home dot files, while the scanner wants `740` or less |

## k3s and host boundaries

- k3s runs on embedded etcd (`cluster-init: true`) and SELinux enforcing. Configs live in `/etc/rancher/k3s/` rather than `/var/lib/rancher/k3s/server/` to separate config from state.
- The installer would pick the el9 SELinux policy, so the `k3s` role installs the el10 testing RPM and labels `/usr/local/bin/k3s` before starting k3s. The Rancher testing signing key expires on 24 June 2028.
- Ports 80 and 443 reach Traefik without firewalld rules because ServiceLB forwards them with DNAT and firewalld keeps `StrictForwardPorts=no`.
- The `k3s` role raises per-user inotify limits after `nuc-rhel` hit RHEL's 128-instance limit on 14 December 2026.
- Secrets encryption in etcd protects snapshots, not a node where an attacker has root.

## GitOps and workload rules

- `kubernetes/bootstrap/` holds Helm chart Applications, while `infrastructure/` and `apps/` hold own manifests, one folder per namespace.
- `root` and `argocd` stay in the `default` AppProject because `root` creates the projects. `infrastructure` may create cluster-wide resources, while `apps` may create only namespaced resources and its own `Namespace`.
- Own apps declare requests and a memory limit. Helm charts keep defaults while `nuc-rhel` uses about 5.8 of 30 GiB RAM.
- Every namespace under `apps/` has a default-deny NetworkPolicy with explicit allow rules, while platform namespaces do not.
- All chart Applications and ApplicationSets set `retry`. Argo CD does not retry a failed automated sync of the same commit while a chart waits on CRDs.
- `argocd` has no `prune` or finalizer, and `root` has no finalizer, so a bad commit or chart upgrade cannot delete Argo CD.
- `gateway-api-crd` turns off `forceConflicts` because k3s 1.37.3 otherwise fails the bundled chart upgrade every few seconds, see [k3s issue 15100](https://github.com/k3s-io/k3s/issues/15100).
- `monitoring` enforces `privileged` Pod Security because node-exporter reads host processes, network and file systems.
- `local-path` does not enforce its 10 GiB volume claim, so `retentionSize` in Prometheus is the real cap.
- Alertmanager and Grafana have no persistent volumes, so UI changes and silences reset on restart. Dashboards are exported as JSON into Git.
- Stopping the `k3s` service leaves pods running, so Watchdog pings to Healthchecks.io stop only with `k3s-killall.sh` or a NUC outage.
- shortlink's `/healthz` never checks PostgreSQL, so a database outage shows as 5xx responses rather than a pod leaving the Service.
- The backup IAM user has no `s3:DeleteObject` right, so a stolen key cannot erase backups. The S3 lifecycle rules handle 30-day expiry and 30-day version retention instead.
