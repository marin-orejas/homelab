# Scanning k3s with kube-bench

This page checks the k3s cluster of a host against the k3s CIS benchmark with kube-bench and copies the JSON report to the desktop. The scan changes no settings and removes kube-bench from the host when it ends.

## Prerequisites

- The venv and the collections from [Running the host playbooks](running-the-host-playbooks.md).
- k3s running on the host, installed by `site.yml`.
- SSH access to the host and its sudo password.

## Procedure

1. Go to the `ansible/` folder, where Ansible reads `ansible.cfg`:

   ```bash
   cd ansible
   ```

2. Scan the NUC. Ansible asks for the sudo password:

   ```bash
   ansible-playbook playbooks/kube-bench.yml
   ```

   To scan the staging VM, add `-i inventory/staging`.

3. List the checks that failed or need a manual review. The report holds the k3s arguments of the host, so it stays in `~/kube-bench-reports/` and never goes into the repo:

   ```bash
   jq -r '.Controls[].tests[].results[] | select(.status == "FAIL" or .status == "WARN") | "\(.test_number) \(.status) \(.test_desc)"' ~/kube-bench-reports/nuc-rhel-k3s-cis-1.11-<date>.json
   ```

   Here `<date>` is the date of the scan, for example `2026-12-03`.

## Verification

- Show the totals of the report:

  ```bash
  jq .Totals ~/kube-bench-reports/nuc-rhel-k3s-cis-1.11-<date>.json
  ```

  The output is similar to:

  ```text
  {
    "total_pass": 82,
    "total_fail": 0,
    "total_warn": 36,
    "total_info": 14
  }
  ```

  A check with the status `WARN` is a manual check that kube-bench cannot score.

## Additional resources

- [kube-bench](https://github.com/aquasecurity/kube-bench)
- [kube-bench flags and commands](https://github.com/aquasecurity/kube-bench/blob/main/docs/flags-and-commands.md)
- [k3s CIS 1.11 self-assessment guide](https://docs.k3s.io/security/self-assessment-1.11)
