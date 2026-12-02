# 0006: Use embedded etcd

Status: accepted

This record covers which datastore k3s uses on the NUC. It is added with the k3s config in #57.

## Context

- A single k3s server uses SQLite by default. Embedded etcd needs `cluster-init` at the first start.
- The k3s docs back up SQLite by copying `server/db/` and do not say to stop k3s first. A copy of a running database file is not consistent.
- Embedded etcd takes snapshots twice a day by default and uploads them to S3-compatible storage itself.
- A single server can move from SQLite to etcd later, but by then the cluster holds state.

## Decision

k3s uses embedded etcd, with `cluster-init` from the first start. Its snapshots go to the off-site bucket in the Backup and recovery milestone.

## Consequences

- Backups are consistent snapshots, with no extra tool.
- A restore needs the server token as well as a snapshot.
- etcd uses more RAM and writes more to disk than SQLite.
- A single member gives no high availability. When the node fails, the cluster is down until a restore.
- More servers can join later, but etcd needs an odd number of them, so the next step is 3.
