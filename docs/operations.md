# Operations

This page covers recurring manual tasks that run from the desktop outside CI.

## Running the host playbooks

Host changes run manually from the desktop against `nuc-rhel`, and a second run must report `changed=0`. Test risky changes on an optional `staging-rhel` VM first.

1. Set up the Python venv and pinned Ansible collections once from the repo root:

   ```bash
   python -m venv .venv
   . .venv/bin/activate
   pip install -r requirements-dev.txt
   ansible-galaxy install -r ansible/requirements.yml
   ```

2. When using an optional `staging-rhel` VM that was powered off, trigger pending updates before Ansible so `dnf-automatic.timer` does not reboot mid-run. If the Red Hat CDN returns `403`, refresh the subscription first:

   ```bash
   ssh -t staging-rhel sudo subscription-manager refresh
   ssh -t staging-rhel sudo systemctl start dnf-automatic.service
   ```

3. Run `site.yml` from `ansible/`, always passing `-i` because `ansible.cfg` sets no default inventory. Run against `inventory/staging` first when using the optional staging VM:

   ```bash
   cd ansible
   ansible-playbook -i inventory/production site.yml
   ```

4. Run the same command a second time and confirm `changed=0` in the play recap.

## Scanning a host with OpenSCAP

`playbooks/scan.yml` runs a read-only CIS Server Level 1 scan and copies the HTML report to `~/openscap-reports/`.

1. Run the scan from `ansible/` against staging or production:

   ```bash
   cd ansible
   ansible-playbook -i inventory/<environment> playbooks/scan.yml
   ```

   Here `<environment>` is `staging` or `production`.

2. Open the HTML report in `~/openscap-reports/` locally. Never commit reports, because they contain IP and MAC addresses.

## Encrypting a secret with SOPS

Install age from Fedora repositories and the upstream sops binary in `~/.local/bin`, verified against `checksums.txt`. Keep the age private key at `~/.config/sops/age/keys.txt` with mode `600`.

1. Write the plain Kubernetes Secret in `<folder>/<name>.sops.yaml` so `.sops.yaml` matches it.

2. Encrypt the values in place before staging the file. Never commit it unencrypted, because gitleaks does not catch arbitrary strings:

   ```bash
   sops --encrypt --in-place <folder>/<name>.sops.yaml
   ```

   Here `<folder>` is an app or infrastructure folder, such as `kubernetes/apps/shortlink`, and `<name>` is the Secret name.

3. Reference `./<name>.sops.yaml` in `<folder>/secret-generator.yaml` and list the generator in `<folder>/kustomization.yaml`, matching `kubernetes/apps/shortlink/secret-generator.yaml`.

4. Check that every value is encrypted and that the local key decrypts the file cleanly:

   ```bash
   grep -c 'ENC\[' <folder>/<name>.sops.yaml
   sops --decrypt <folder>/<name>.sops.yaml
   ```
