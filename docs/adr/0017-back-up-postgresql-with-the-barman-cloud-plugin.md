# 0017: Back up PostgreSQL with the Barman Cloud Plugin

Status: accepted

This record covers how CloudNativePG sends the database backups to AWS S3. It is added with the `plugin-barman-cloud` app in #97.

## Context

- CloudNativePG 1.26 deprecated its built-in `barmanObjectStore` backups, and 1.32 removes them.
- The built-in method needs the Barman Cloud tools in the PostgreSQL image. Only the deprecated `system` images carry them, and the lab runs a `minimal` one.
- A `pg_dump` CronJob gives a single restore point a day and no WAL in between.

## Decision

The Barman Cloud Plugin runs next to the operator in `cnpg-system`. Each database sends its WAL and a daily base backup to the backup bucket through its own `ObjectStore`.

## Consequences

- A restore can reach any point in time since the oldest base backup in the bucket, about 30 days back.
- The PostgreSQL image stays `minimal`, because the plugin brings the Barman Cloud tools in a sidecar.
- The plugin gets its TLS certificates from cert-manager, so cert-manager must run before any backup does.
- The IAM key has no delete right, so the plugin keeps no retention policy. The bucket lifecycle rule deletes old backups instead.
- The `Backup` objects in the cluster stay after their files expire in the bucket.
