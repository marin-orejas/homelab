# Scanning the host with OpenSCAP

This page scans a host against the CIS Server Level 1 profile with OpenSCAP and copies the HTML report to the desktop. The scan installs the scanner and changes no settings.

## Prerequisites

- Ansible in the venv with the versions in `requirements-dev.txt`, and the collections from `ansible/requirements.yml`.
- SSH access to the host and its sudo password.

## Procedure

1. Go to the `ansible/` folder, where Ansible reads `ansible.cfg`:

   ```bash
   cd ansible
   ```

2. Scan the NUC. Ansible asks for the sudo password, and the scan takes a few minutes:

   ```bash
   ansible-playbook playbooks/scan.yml
   ```

   To scan the staging VM, add `-i inventory/staging`.

3. Open the report in the browser:

   ```bash
   xdg-open ~/openscap-reports/nuc-rhel-cis-server-l1-<date>.html
   ```

   `<date>` is the date of the scan, for example `2026-11-29`.

The report has the IP and MAC addresses of the host, so it stays in `~/openscap-reports/` and never goes into the repo.

## Verification

- List the reports on the desktop:

  ```bash
  ls ~/openscap-reports/
  ```

  The output is similar to:

  ```text
  nuc-rhel-cis-server-l1-2026-11-29.html
  ```

## Additional resources

- [Scanning the system for configuration compliance](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/10/html/security_hardening/scanning-the-system-for-configuration-compliance)
- [SCAP Security Guide profiles supported in RHEL 10](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/10/html/security_hardening/scap-security-guide-profiles-supported-in-rhel-10)
- [oscap man page](https://man.archlinux.org/man/oscap.8.en)
- [ansible.builtin.fetch](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/fetch_module.html)
