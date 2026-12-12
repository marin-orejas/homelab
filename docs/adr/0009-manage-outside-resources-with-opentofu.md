# 0009: Manage outside resources with OpenTofu

Status: superseded by 0016

This record covers the resources outside the NUC: the DNS zone and the off-site backup bucket. It is added with the DNS zone in #77.

## Context

- The DNS zone and the off-site backup bucket live outside the NUC, so neither Ansible nor Argo CD manages them.
- A change by hand in a web UI leaves no history and no review.
- Terraform is under the BUSL licence since 2023, which is not an open source licence.
- HCP Terraform has no confirmed free tier for the state.

## Decision

Outside resources are code in `tofu/`, applied with OpenTofu from the desktop. OpenTofu encrypts the state, which lives in its own R2 bucket, made once by hand.

## Consequences

- Every change to DNS or the buckets goes through a pull request, and `tofu plan` shows drift.
- OpenTofu uses the same language and providers as Terraform, so the skills carry over.
- The state passphrase is one more recovery key, and without it the state is lost.
- The state bucket is a hand step outside the code.
- The plan runs on the desktop, not in CI, so a pull request shows no plan.
