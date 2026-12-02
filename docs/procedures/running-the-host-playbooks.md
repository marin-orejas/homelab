# Running the host playbooks

This page applies `site.yml` to the staging VM first and then to the NUC. A second run on each host shows that the playbooks leave nothing to change.

## Prerequisites

- The hosts `staging-rhel` and `nuc-rhel` in `~/.ssh/config` on the desktop, with the user, address and key of each. [Installing RHEL on the NUC](installing-rhel-on-the-nuc.md) and [Creating the staging VM](creating-the-staging-vm.md) add them.
- The sudo password of each host. Ansible asks for it at the start of each run, see [ADR 0001](../adr/0001-manage-the-host-with-ansible.md).

## Procedure

1. Create a Python venv in the repo root:

   ```bash
   python -m venv .venv
   ```

2. Activate the venv:

   ```bash
   . .venv/bin/activate
   ```

3. Install Ansible and the linters in the versions that the lint check uses:

   ```bash
   pip install -r requirements-dev.txt
   ```

4. Install the CIS role and the collections, each pinned to an exact version:

   ```bash
   ansible-galaxy install -r ansible/requirements.yml
   ```

5. Go to the `ansible/` folder, where Ansible reads `ansible.cfg` with the production inventory as default:

   ```bash
   cd ansible
   ```

6. Run the playbooks on the staging VM. Without `-i inventory/staging`, the run reaches the NUC:

   ```bash
   ansible-playbook -i inventory/staging site.yml
   ```

   Go on to the NUC only when the recap shows `failed=0`.

7. Run the playbooks on the NUC:

   ```bash
   ansible-playbook site.yml
   ```

## Verification

- Run the playbooks again on each host. A second run changes nothing:

  ```bash
  ansible-playbook -i inventory/staging site.yml
  ansible-playbook site.yml
  ```

  The output of each run ends similar to:

  ```text
  PLAY RECAP *********************************************************************
  nuc-rhel                   : ok=179  changed=0    unreachable=0    failed=0    skipped=123  rescued=0    ignored=0
  ```

## Additional resources

- [ansible-playbook](https://docs.ansible.com/ansible/latest/cli/ansible-playbook.html)
- [Installing collections](https://docs.ansible.com/ansible/latest/collections_guide/collections_installing.html)
- [Linux System Roles](https://linux-system-roles.github.io/)
