# Restoring the shortlink database from AWS S3

This page restores the shortlink database from the backup bucket into a second cluster next to the running one. It proves that the backups work, and the restored cluster is deleted at the end.

## Prerequisites

- kubectl on the desktop, as [Accessing the cluster from the desktop](accessing-the-cluster-from-the-desktop.md) shows.
- A completed base backup of `shortlink-db`, which `kubectl -n shortlink get backup` lists in the `completed` phase.

## Procedure

1. Close the current WAL file of the running database, so the restore gets the latest rows:

   ```bash
   kubectl -n shortlink exec shortlink-db-1 -c postgres -- psql -tAc 'SELECT pg_walfile_name(pg_switch_wal())'
   ```

2. Show the last WAL file in the bucket:

   ```bash
   kubectl -n shortlink exec shortlink-db-1 -c postgres -- psql -tAc 'SELECT last_archived_wal FROM pg_stat_archiver'
   ```

   It must match the file name from the previous step. If it does not, wait a minute and run it again.

3. Write the restored cluster to a file outside the repo, with the image of the running one. The commands run in the root of the repo:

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
             serverName: shortlink-db
     storage:
       size: 2Gi
   EOF
   ```

4. Create the restored cluster:

   ```bash
   kubectl apply -f /tmp/shortlink-db-restore.yaml
   ```

5. Wait until the restored cluster is ready:

   ```bash
   kubectl -n shortlink wait cluster/shortlink-db-restore --for=condition=Ready --timeout=15m
   ```

## Verification

- Count the links and hash them in both clusters:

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

  The same count and hash on both lines mean the restored cluster holds the same links. Then delete the restored cluster and its volume:

  ```bash
  kubectl -n shortlink delete cluster shortlink-db-restore
  ```

## Additional resources

- [Barman Cloud Plugin usage](https://cloudnative-pg.io/plugin-barman-cloud/docs/usage/)
- [CloudNativePG recovery](https://cloudnative-pg.io/documentation/current/recovery/)
