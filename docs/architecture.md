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
| Inventory | production group | staging group |

Every host role runs on `staging-rhel` first, then on `nuc-rhel`. The hand steps before Ansible are in [Installing RHEL on the NUC](procedures/installing-rhel-on-the-nuc.md) and [Creating the staging VM](procedures/creating-the-staging-vm.md).

## Host access

- sshd accepts only key login. The System Role `sshd` turns password and keyboard-interactive login off in `/etc/ssh/sshd_config.d/00-ansible_system_role.conf`. sshd keeps the first value it reads, and this file sorts before `50-redhat.conf`.
- firewalld allows only the `ssh` service, in the runtime and the permanent config. The System Role `firewall` removes `cockpit` and `dhcpv6-client`: Cockpit is not used, and the home network gives no DHCPv6 data.

## Host baseline

- The hostname is the inventory name, `nuc-rhel` or `staging-rhel`.
- SELinux runs in enforcing mode with the targeted policy.
- The system-wide crypto policy is `DEFAULT`. `FUTURE` would refuse RSA keys shorter than 3072 bits.
- chrony syncs the clock with the RHEL pool `2.rhel.pool.ntp.org`.
- journald keeps logs on disk in `/var/log/journal`, up to 1 GiB.
- yggdrasil is stopped and disabled, so the Red Hat console cannot run playbooks on the host. The host stays registered, and Red Hat Lightspeed still gets its data.

The System Roles `selinux`, `crypto_policies`, `timesync` and `journald` set these values. The hostname and yggdrasil are single tasks in `host.yml`.

## Updates

dnf-automatic installs security updates every night between 03:00 and 04:00. It reboots the host only when an updated package needs it, for example the kernel. No System Role covers dnf-automatic, so the own role `dnf_automatic` sets it up.

The run is started by `dnf-automatic.timer`. Starting `dnf-automatic.service` by hand installs updates at once and can reboot the host.

## CIS baseline

The OpenSCAP scan on 2026-11-29 measured `nuc-rhel` against the CIS Server Level 1 profile from `scap-security-guide` 0.1.82.

| Result | Value |
|---|---|
| Score | 77.05% |
| Rules passed | 176 |
| Rules failed | 116 |
| Rules not applicable | 32 |

The score uses the default XCCDF model, so it is not the share of passed rules. The failed rules are fixed in stages, see [ADR 0002](adr/0002-apply-cis-in-stages.md). [Scanning the host with OpenSCAP](procedures/scanning-the-host-with-openscap.md) shows how to run the scan.

## Control node

Ansible runs on the Fedora desktop from a Python venv with the versions in `requirements-dev.txt`. These are the same versions that the lint check uses.

The hosts have no Ansible installed. They need only SSH and Python.

## How a run works

- Every command runs from `ansible/`, where Ansible reads `ansible.cfg` and picks the production inventory.
- A run on staging passes `-i inventory/staging`. Without it, a run reaches only the NUC.
- Ansible connects over SSH with the host alias. User, address and key come from `~/.ssh/config` on the desktop, not from the repo.
- On each host, it runs its modules with `/usr/bin/python3`, set in `group_vars/all.yml` of each inventory.
- Tasks that need root use `sudo`. Ansible asks for the password at the start of each run, see [ADR 0001](adr/0001-manage-the-host-with-ansible.md).

## Ansible layout

| Path | Content |
|---|---|
| `ansible/ansible.cfg` | Default inventory, roles path, sudo password prompt |
| `ansible/requirements.yml` | Collections, each pinned to an exact version |
| `ansible/site.yml` | Entry point that imports the playbooks |
| `ansible/playbooks/host.yml` | Host configuration with System Roles and the own role `dnf_automatic` |
| `ansible/playbooks/scan.yml` | OpenSCAP scan against CIS Server Level 1, not imported in `site.yml` |
| `ansible/roles/dnf_automatic/` | Own role for nightly security updates |
| `ansible/inventory/production/` | The NUC and its variables |
| `ansible/inventory/staging/` | The staging VM and its variables |

The System Roles come from `fedora.linux_system_roles`. Its dependencies `ansible.posix`, `community.general` and `containers.podman` are pinned too, so a clean install gets the same versions everywhere.
