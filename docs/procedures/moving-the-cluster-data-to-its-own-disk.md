# Moving the cluster data to its own disk

This page moves the local-path volumes of a running k3s host from the system disk to the data disk. A new host needs none of it, because `site.yml` mounts the disk before it installs k3s.

## Prerequisites

- An empty data disk in the host. The System Role `storage` refuses to format a disk that holds old data.
- The disk in `k3s_data_disk` in the `group_vars` of the host's inventory.
- The Python venv and the collections from [Running the host playbooks](running-the-host-playbooks.md).
- On the NUC, a completed backup of `shortlink-db` from the same day, which `kubectl -n shortlink get backup` lists.

## Procedure

Do not run `site.yml` or `storage.yml` before step 5. The mount hides the volumes, and each pod that restarts then gets an empty one.

1. On the NUC only, count the links and hash them, and keep the output:

   ```bash
   kubectl -n shortlink exec shortlink-db-1 -c postgres -- psql -d shortlink -tAc \
     "SELECT count(*), md5(string_agg(code || ' ' || url, ',' ORDER BY code)) FROM links"
   ```

2. Log in to the host:

   ```bash
   ssh <host>
   ```

   `<host>` is `staging-rhel` or `nuc-rhel`.

3. Stop k3s and its containers. `systemctl stop k3s` leaves the containers running, and they keep writing to the volumes:

   ```bash
   sudo /usr/local/bin/k3s-killall.sh
   ```

4. Save the owner, mode and SELinux label of each file:

   ```bash
   sudo find /var/lib/rancher/k3s/storage -mindepth 1 -printf "%U:%G %m %Z %P\n" | sort > /tmp/storage-before.txt
   ```

5. Move the volumes out of the way of the mount:

   ```bash
   sudo mv /var/lib/rancher/k3s/storage /var/lib/rancher/k3s/storage.old
   ```

6. On the desktop, in the `ansible/` folder, format and mount the data disk:

   ```bash
   ansible-playbook -i inventory/<environment> playbooks/storage.yml
   ```

   `<environment>` is `staging` or `production`.

7. On the host, copy the volumes with their owners, modes and labels:

   ```bash
   sudo cp -a /var/lib/rancher/k3s/storage.old/. /var/lib/rancher/k3s/storage/
   ```

8. Compare the copy with the saved list. No output means that they match:

   ```bash
   sudo find /var/lib/rancher/k3s/storage -mindepth 1 -printf "%U:%G %m %Z %P\n" | sort | diff /tmp/storage-before.txt -
   ```

9. Start k3s:

   ```bash
   sudo systemctl start k3s
   ```

10. On the desktop, run all playbooks. The run restores the SELinux label of the mount point, which the copy replaced:

    ```bash
    ansible-playbook -i inventory/<environment> site.yml
    ```

11. On the NUC only, repeat the command from step 1. The count and the hash must be the same.

12. On the host, delete the old volumes. This removes the only local copy from before the move:

    ```bash
    sudo rm -rf /var/lib/rancher/k3s/storage.old
    ```

## Verification

- Show the mount on the host:

  ```bash
  findmnt -o SOURCE,FSTYPE,TARGET /var/lib/rancher/k3s/storage
  ```

  The output is similar to:

  ```text
  SOURCE   FSTYPE TARGET
  /dev/sda xfs    /var/lib/rancher/k3s/storage
  ```

- Run the playbooks again on the desktop. The recap shows `changed=0`:

  ```bash
  ansible-playbook -i inventory/<environment> site.yml
  ```

## Additional resources

- [System Role storage](https://github.com/linux-system-roles/storage)
- [k3s volumes and storage](https://docs.k3s.io/storage)
- [Stopping k3s](https://docs.k3s.io/upgrades/killall)
