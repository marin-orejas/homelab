# Recovery

This page lists the recovery keys stored outside Git, the non-destructive database restore test and the cluster rebuild drill.

## Recovery keys

All recovery keys live in the Bitwarden cloud vault, never only on `nuc-rhel`. Losing any key in this table permanently loses encrypted secrets, state or off-site backups:

| Key | Used by | Impact if lost |
|---|---|---|
| age private key (`keys.txt`) | SOPS on the desktop and `sops-age` in `argocd` | Every SOPS Secret in Git becomes unreadable |
| OpenTofu state passphrase (`TF_VAR_state_passphrase`) | Encrypted state in `makilele-homelab-state` | OpenTofu state cannot be decrypted |
| AWS Builder ID, MFA and recovery e-mail | AWS project holding S3 state and PostgreSQL backups | Loss of access to backups and state |

Keep these secondary credentials in Bitwarden as well for a faster rebuild, though each can be rotated or reset:

| Credential | Used for |
|---|---|
| Tailscale OAuth client secret (`tskey-client-...`) | Joining `nuc-rhel` to the tailnet, also encrypted in `all.sops.yml` |
| SSH private keys and host sudo passwords | Ansible and SSH access to `nuc-rhel` |
| Argo CD admin password and external logins | Argo CD UI, Red Hat, Cloudflare, Telegram and Healthchecks.io |

## Testing a database restore

This drill restores `shortlink-db` from AWS S3 into `shortlink-db-restore` next to the running cluster, then deletes it. A completed base backup must exist in `kubectl -n shortlink get backup`.

1. Switch the WAL file of the running database so the latest rows reach AWS S3:

   ```bash
   kubectl -n shortlink exec shortlink-db-1 -c postgres -- psql -tAc 'SELECT pg_walfile_name(pg_switch_wal())'
   ```

2. Confirm that the same WAL file is archived in S3. Wait a minute and retry if it differs:

   ```bash
   kubectl -n shortlink exec shortlink-db-1 -c postgres -- psql -tAc 'SELECT last_archived_wal FROM pg_stat_archiver'
   ```

3. Write the restored cluster manifest outside the repo, matching the running image from `kubernetes/apps/shortlink/database.yaml`:

   ```bash
   image=$(awk '/imageName:/ {print $2}' kubernetes/apps/shortlink/database.yaml)
   cat > /tmp/shortlink-db-restore.yaml <<EOF
   ---
   apiVersion: postgresql.cnpg.io/v1
   kind: Cluster
   metadata:
     name: shortlink-db-restore
     namespace: shortlink
   spec:
     instances: 1
     imageName: $image
     bootstrap:
       recovery:
         source: shortlink-db
     externalClusters:
       - name: shortlink-db
         plugin:
           name: barman-cloud.cloudnative-pg.io
           parameters:
             barmanObjectName: shortlink-backup
             serverName: shortlink-db-v2
     storage:
       size: 2Gi
   EOF
   ```

4. Apply the manifest and wait until the restored cluster is ready:

   ```bash
   kubectl apply -f /tmp/shortlink-db-restore.yaml
   kubectl -n shortlink wait cluster/shortlink-db-restore --for=condition=Ready --timeout=15m
   ```

5. Compare the link count and MD5 hash in both clusters:

   ```bash
   for pod in shortlink-db-1 shortlink-db-restore-1; do
     kubectl -n shortlink exec "$pod" -c postgres -- psql -d shortlink -tAc \
       "SELECT count(*), md5(string_agg(code || ' ' || url, ',' ORDER BY code)) FROM links"
   done
   ```

   The output is similar to:

   ```text
   14|5d41402abc4b2a76b9719d911017c592
   14|5d41402abc4b2a76b9719d911017c592
   ```

6. Delete the restored cluster and its volume once both lines match:

   ```bash
   kubectl -n shortlink delete cluster shortlink-db-restore
   ```

## Cluster and data-disk rebuild drill

A cluster and data-disk rebuild drill ran on `nuc-rhel` on 24 December 2026 without reinstalling RHEL 10. It wiped k3s, `/etc/rancher`, `/var/lib/rancher/k3s`, `k3s-selinux` and the XFS data disk, while keeping the OS, SSH, Wi-Fi and Tailscale intact.

| Metric | Measured result |
|---|---|
| Date | 24 December 2026 |
| RTO | 18 min 48 s (8 min 14 s for `site.yml`) |
| RPO | 0 (all 4 rows and MD5 hash in `links` matched) |
| Post-drill backup | Base backup completed under `shortlink-db-v2`, WAL archiving healthy |

To repeat the rebuild from Git and AWS S3:

1. Switch the WAL on `shortlink-db-1` and confirm `pg_stat_archiver` archived it to AWS S3.
2. Point `bootstrap.recovery` in `kubernetes/apps/shortlink/database.yaml` to the previous `serverName`, keep `database` and `owner`, and set a new `serverName` under `plugins`. Merge only right before wiping k3s, because CloudNativePG rejects `spec.bootstrap` edits on a live cluster.
3. Uninstall k3s, remove `/etc/rancher`, `/var/lib/rancher/k3s` and `k3s-selinux`, unmount `/var/lib/rancher/k3s/storage`, drop its `/etc/fstab` line and run `wipefs -a` on the data disk.
4. Run `site.yml` against `nuc-rhel`, then bootstrap kubeconfig, `sops-age` and Argo CD as in [Setup](setup.md).
5. Verify all 11 Applications, the restored `links` hash and the new base backup, then run `site.yml` again for `changed=0`.
