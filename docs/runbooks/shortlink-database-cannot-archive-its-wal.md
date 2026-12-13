# shortlink database cannot archive its WAL

This runbook applies to the `ShortlinkWALArchiveFailing` alert.

## Meaning

The last attempt to send a WAL file of `shortlink-db` to AWS S3 failed, and no attempt since then succeeded. PostgreSQL keeps the WAL files on its volume and tries again every minute.

## Impact

- A restore from the bucket reaches only the last archived WAL file, so the changes after it exist only on the NUC.
- The WAL files pile up on the database volume, and a full volume stops the database.

## Diagnosis

1. Show the archiving condition of the cluster:

   ```bash
   kubectl -n shortlink get cluster shortlink-db -o jsonpath='{.status.conditions[?(@.type=="ContinuousArchiving")]}'
   ```

   The reason `ContinuousArchivingFailing` confirms the alert, and the message names the failed WAL file.

2. Show the errors of the Barman Cloud sidecar from the last 15 minutes:

   ```bash
   kubectl -n shortlink logs shortlink-db-1 -c plugin-barman-cloud --since=15m | grep -i error
   ```

   `AccessDenied` points to the IAM policy or the key, and a timeout points to the network.

3. Show the IAM policy of the backup user:

   ```bash
   aws iam get-user-policy --user-name homelab-backup --policy-name write-backup-bucket --profile homelab
   ```

   `NoSuchEntity` means the policy is gone.

4. Show the free space on the database volume:

   ```bash
   kubectl -n shortlink exec shortlink-db-1 -c postgres -- df -h /var/lib/postgresql/data
   ```

## Mitigation

1. Restore the IAM policy and the key of the backup user from Git:

   ```bash
   tofu -chdir=tofu apply
   ```

2. Replace the `shortlink-backup-s3` Secret as [Encrypting a secret with SOPS](../procedures/encrypting-a-secret-with-sops.md) shows, if OpenTofu replaced the key in the previous step.

3. Check that the database NetworkPolicy still lets the database reach port 443, if the log shows a timeout.

## Verification

- Show the archiving condition again:

  ```bash
  kubectl -n shortlink get cluster shortlink-db -o jsonpath='{.status.conditions[?(@.type=="ContinuousArchiving")].status}'
  ```

  The output `True` means the WAL archive works again, and the alert resolves within 5 minutes.
