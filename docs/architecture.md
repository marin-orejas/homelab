# Architecture

This page shows the parts of the lab and how they connect. It covers the host layer and the k3s layer, which Ansible configures from the desktop.

```mermaid
flowchart LR
    subgraph desktop["Fedora desktop"]
        ansible["Ansible"]
        kubectl["kubectl"]
        subgraph staging["staging-rhel: KVM VM, RHEL 10"]
            k3s_staging["k3s"]
        end
    end
    subgraph nuc["nuc-rhel: NUC, RHEL 10"]
        k3s_nuc["k3s"]
    end
    ansible -- SSH --> staging
    ansible -- SSH --> nuc
    kubectl -- HTTPS --> k3s_nuc
```

## Hosts

| Part | `nuc-rhel` | `staging-rhel` |
|---|---|---|
| Machine | NUC | KVM VM on the desktop, 2 vCPU, 4 GiB RAM |
| OS | RHEL 10 | RHEL 10 |
| Network | Wi-Fi, static address `192.168.1.10` | libvirt NAT network `default`, DHCP |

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

The role `ansible-lockdown/RHEL10-CIS` applies the first stage from [ADR 0002](adr/0002-apply-cis-in-stages.md). It covers the Level 1 Server rules of the CIS RHEL 10 benchmark v1.0.1, except the rules the role marks as highly disruptive.

- The role selects Level 2 rules only by tag, so `ansible.cfg` skips the tag `level2-server`. A `--skip-tags` option on the command line replaces that list, and the run then applies Level 2 too.
- The CIS role sets the crypto policy, because only it creates the CIS policy modules. The System Role `crypto_policies` is not used.
- auditd rotates its logs, against rule 6.3.2.2. With every log kept, a full disk halts the only node.

These rules are off:

| Rule | Reason |
|---|---|
| 2.3.2, 2.3.3 | The System Role `timesync` owns the chrony files and runs chronyd as the `chrony` user |
| 3.1.2 | The rule switches off the Wi-Fi, the only network link of `nuc-rhel` |
| 3.3.1.1 to 3.3.1.3 | k3s routes pod traffic through the host, so IPv4 forwarding stays on |
| 6.2.1.3, 6.2.2.2 to 6.2.2.4 | The System Role `journald` owns the journald config, with compression, persistent storage, a 1,024 MB limit and no forwarding to syslog |
| 7.1.11 | kubelet keeps the termination log of each pod world-writable and creates it again at each pod start |

## CIS baseline

The OpenSCAP scan on 2026-11-29 measured `nuc-rhel` against the CIS Server Level 1 profile from `scap-security-guide` 0.1.82.

| Result | Value |
|---|---|
| Score | 77.05% |
| Rules passed | 176 |
| Rules failed | 116 |
| Rules not applicable | 32 |

The score uses the default XCCDF model, so it is not the share of passed rules. The failed rules are fixed in stages, see [ADR 0002](adr/0002-apply-cis-in-stages.md). [Scanning the host with OpenSCAP](procedures/scanning-the-host-with-openscap.md) shows how to run the scan.

## k3s

Each host runs a single-node k3s cluster on embedded etcd, with SELinux enforcing. The own role `k3s` installs the pinned version, see [ADR 0005](adr/0005-use-k3s.md) and [ADR 0006](adr/0006-use-embedded-etcd.md).

- The installer comes from the tag of the pinned version. It checks the k3s binary against the SHA-256 sum of the same release.
- The installer would pick the el9 SELinux policy, so it skips the policy RPM. The role installs the el10 RPM from a `k3s-selinux` testing release.
- The Rancher testing key signs that RPM, and the role checks the key by its fingerprint. The key expires on 24 June 2028.
- The installer labels the binary for SELinux only when it installs the policy RPM itself. The role sets the label, then starts k3s, because systemd cannot run the binary without it.
- A new pinned version reruns the installer, which replaces the binary but does not restart k3s. The role labels the new binary first and restarts k3s after it.
- `nuc-rhel` pins its node IP to `192.168.1.10`, because a plugged cable changes the default route. `staging-rhel` uses its DHCP address.
- firewalld opens only the API port to the LAN. The pod and service ranges sit in the `trusted` zone, or firewalld drops the traffic between pods and to the cluster DNS.
- kubectl on the desktop reaches only `nuc-rhel`, as [Accessing the cluster from the desktop](procedures/accessing-the-cluster-from-the-desktop.md) shows. On `staging-rhel`, `k3s kubectl` runs on the VM itself.
- k3s runs on IPv4 only, because the home network gives no global IPv6 address.

## k3s hardening

The role applies the [k3s hardening guide](https://docs.k3s.io/security/hardening-guide) for v1.29 and newer.

- The kubelet refuses to start when 4 kernel parameters differ from its defaults. The role sets them in `/etc/sysctl.d/90-kubelet.conf` before k3s starts.
- Pod Security enforces `restricted` in every namespace except `kube-system`, where the bundled parts run. A pod that runs as root or keeps its capabilities is rejected.
- The audit log records every API request at the `Metadata` level, so request bodies and Secret values stay out of it. It keeps 10 files of 100 MB for 30 days, in a folder with mode `700`.
- Secrets are encrypted with AES-CBC in etcd and its snapshots. The key sits on the node, so the encryption protects the snapshots, not a node where someone has root.
- EventRateLimit caps Events per namespace and per user, with the example limits from the Kubernetes docs.
- The admission and audit configs sit in `/etc/rancher/k3s/` next to `config.yaml`, not in `/var/lib/rancher/k3s/server/` as in the guide. `/etc` holds the config, and `/var/lib` holds the k3s state.
