# shortlink database cannot archive its WAL

This runbook applies to the `ShortlinkWALArchiveFailing` alert.

## Meaning

The database cannot send its WAL files to AWS S3. It keeps them on the data disk and tries again every minute.

## Impact

shortlink still works, but a restore loses every change made since the last archived WAL file. The kept files fill the data disk until the archive works again.

## Diagnosis

1. Show the errors from the last 15 minutes. `AccessDenied` or `InvalidAccessKeyId` points to AWS, and a timeout points to the network:

   ```bash
   kubectl -n shortlink logs shortlink-db-1 -c plugin-barman-cloud --since=15m | grep -i error
   ```

2. Show the last changes. A change from just before the first error is the likely cause:

   ```bash
   git fetch
   git log -5 --format='%h %ci %s' origin/main -- kubernetes/apps/shortlink tofu
   ```

## Mitigation

- AWS refuses the key: restore the user, its policy and its key from Git. OpenTofu shows the changes and asks before it makes them:

  ```bash
  aws login --profile homelab
  set -a && . ~/.config/homelab/tofu.env && set +a
  tofu -chdir=tofu apply
  ```

- OpenTofu made a new key: copy both outputs into the Secret, and merge the change:

  ```bash
  tofu -chdir=tofu output -raw backup_access_key_id
  tofu -chdir=tofu output -raw backup_secret_access_key
  sops edit kubernetes/apps/shortlink/backup-s3.sops.yaml
  ```

- The network fails: check the internet link of the NUC first.

- A change broke it: revert its commit on a branch and open a pull request. Argo CD undoes a fix made with kubectl:

  ```bash
  git switch -c fix/shortlink-revert origin/main
  git revert --no-edit <commit>
  ```

Here `<commit>` comes from the output of the diagnosis.

## Verification

- Show the active shortlink alerts. An empty list means that the problem is fixed:

  ```bash
  kubectl -n monitoring exec alertmanager-kube-prometheus-stack-alertmanager-0 -c alertmanager -- \
    amtool alert query 'alertname=~"Shortlink.*"' --alertmanager.url=http://localhost:9093
  ```
