# 0013: Run PostgreSQL with CloudNativePG

Status: accepted

This record covers how apps in the lab get their PostgreSQL databases. It is added with the `cloudnative-pg` app in #89.

## Context

- shortlink needs PostgreSQL now, and Vaultwarden needs it in the Apps milestone.
- A StatefulSet written by hand needs its own scripts for the first start, upgrades, failover and backups.
- A managed database such as Amazon RDS costs money each month and runs outside the cluster that Git describes.
- The Backup and recovery milestone backs up every database to AWS S3.

## Decision

The CloudNativePG operator runs PostgreSQL, and each app has its own `Cluster` object in its folder under `kubernetes/apps/`.

## Consequences

- A new database is a single manifest in Git. The operator creates its pods, volume, Services and the Secret with the app's login.
- Each instance serves its metrics on a fixed port, and Prometheus reads them through a PodMonitor.
- Backups to S3 come through the Barman Cloud plugin, with no change to the app.
- The NUC is a single node, so each cluster has a single instance and stops when the node stops.
- The CRDs and webhooks are cluster-wide, so a broken operator upgrade affects every database at once.
