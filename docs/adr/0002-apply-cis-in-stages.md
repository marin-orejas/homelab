# 0002: Apply CIS in stages

Status: accepted

This record covers how the NUC moves toward the CIS benchmark. It is added with the first scan in #24.

## Context

- The host roles set SSH, firewalld, SELinux, the crypto policy, time sync, logs and updates. Nothing measured the host against a benchmark yet.
- The CIS RHEL 10 benchmark has many rules. Its Server Level 1 profile is meant to keep a server usable.
- OpenSCAP with `scap-security-guide`, both shipped in RHEL, checks a host against the benchmark and gives a score. The scan changes no settings.
- The `ansible-lockdown/RHEL10-CIS` role applies the benchmark with Ansible. It warns that a run on a working host can break it.
- Some rules clash with k3s, which comes in a later milestone. For example, CIS turns IP forwarding off, and k3s needs it on.
- SSH from the desktop is the only way to manage the NUC. A wrong rule can lock it out.

## Decision

The NUC is scanned with OpenSCAP against CIS Server Level 1 first, and that score is the baseline. CIS rules are then applied in stages, each in its own PR, tested on `staging-rhel` first and followed by a new scan.

## Consequences

- Each stage has a score to compare with the one before.
- A rule that breaks the host shows up on staging, in a small change that is easy to revert.
- The host stays below full CIS until the last stage.
- Rules that clash with k3s stay failed, each with its reason in `docs/`.
- The scan installs `openscap-scanner` and `scap-security-guide` on the host.
- The report has IP and MAC addresses, so it stays on the desktop. Only the score goes into the repo.
