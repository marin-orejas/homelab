# Architecture

This page shows the parts of the lab and how they connect. It covers the host layer, which Ansible configures from the desktop.

```mermaid
flowchart LR
    subgraph desktop["Fedora desktop"]
        ansible["Ansible"]
        staging["staging-rhel: KVM VM, RHEL 10"]
    end
    ansible -- SSH --> staging
    ansible -- SSH --> nuc["nuc-rhel: NUC, RHEL 10"]
```

## Hosts

| Part | `nuc-rhel` | `staging-rhel` |
|---|---|---|
| Machine | NUC | KVM VM on the desktop, 2 vCPU, 4 GiB RAM |
| OS | RHEL 10 | RHEL 10 |
| Network | Wi-Fi, static address `192.168.1.10` | libvirt NAT network `default`, DHCP |

Every host change runs on `staging-rhel` first, then on `nuc-rhel`, as [Running the host playbooks](procedures/running-the-host-playbooks.md) shows. The hand steps before Ansible are in [Installing RHEL on the NUC](procedures/installing-rhel-on-the-nuc.md) and [Creating the staging VM](procedures/creating-the-staging-vm.md).

## Host access

- sshd accepts only key login. The System Role `sshd` writes its drop-in so that it sorts before `50-redhat.conf`, because sshd keeps the first value it reads.
- firewalld allows only SSH. Cockpit is closed because the lab does not use it, and `dhcpv6-client` because the home network gives no DHCPv6 data.

## Host baseline

- The crypto policy stays `DEFAULT`, because `FUTURE` refuses RSA keys shorter than 3072 bits.
- yggdrasil is off, so the Red Hat console cannot run playbooks on the host. The host stays registered, and Red Hat Lightspeed still gets its data.

## Updates

dnf-automatic installs security updates every night and reboots the host only when an updated package needs it, for example the kernel. No System Role covers dnf-automatic, so the own role `dnf_automatic` sets it up.

`dnf-automatic.timer` starts the nightly run. Starting `dnf-automatic.service` by hand installs updates at once and can reboot the host.

## CIS baseline

The OpenSCAP scan on 2026-11-29 measured `nuc-rhel` against the CIS Server Level 1 profile from `scap-security-guide` 0.1.82.

| Result | Value |
|---|---|
| Score | 77.05% |
| Rules passed | 176 |
| Rules failed | 116 |
| Rules not applicable | 32 |

The score uses the default XCCDF model, so it is not the share of passed rules. The failed rules are fixed in stages, see [ADR 0002](adr/0002-apply-cis-in-stages.md). [Scanning the host with OpenSCAP](procedures/scanning-the-host-with-openscap.md) shows how to run the scan.
