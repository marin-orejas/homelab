# 0016: Keep the state and the backups in AWS S3

Status: accepted

This record covers where the OpenTofu state and the off-site backups live. It is added with the state move in #96 and replaces [ADR 0009](0009-manage-outside-resources-with-opentofu.md).

## Context

- ADR 0009 keeps the OpenTofu state in Cloudflare R2, and the database backups need an off-site bucket too.
- The Barman Cloud Plugin for the backups documents AWS S3 and a few S3-compatible stores, but not R2.
- The R2 keys sit in `AWS_*` variables, which the AWS provider would read as its own.
- The domain is registered with Cloudflare Registrar, which needs Cloudflare nameservers, so the DNS stays with Cloudflare.

## Decision

Outside resources stay code in `tofu/`, applied with OpenTofu from the desktop. The state and the backups live in AWS S3 in `eu-north-1`, and Cloudflare keeps only the domain and its DNS.

## Consequences

- One provider holds all the storage, with a single sign-in.
- The CLI and OpenTofu use short-lived keys from `aws login`, with no admin key on the desktop.
- The state bucket is a hand step outside the code, like the R2 bucket before.
- The `RegionFloor` SCP of the AWS sign-up keeps resources in `eu-north-1`, `us-east-1` and `us-west-2`.
- AWS bills past its credits, so a budget alarm watches the cost.
- The state passphrase stays a recovery key, and the plan still runs on the desktop, not in CI.
