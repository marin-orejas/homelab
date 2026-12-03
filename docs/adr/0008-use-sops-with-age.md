# 0008: Use SOPS with age

Status: accepted

This record covers how secrets reach the cluster from Git. It is added with KSOPS in #60.

## Context

- Apps and platform tools need secrets, and Git is the only source of the cluster state.
- No secret may reach Git in plain form (ADR 0003).
- Only the Sealed Secrets controller can decrypt its files, so a secret cannot be read or edited on the desktop.
- External Secrets Operator and Vault need a secret store, which is one more server to run and back up.

## Decision

Secrets are encrypted with SOPS and an age key before the commit, and KSOPS decrypts them in Argo CD. The age private key lives in the password manager and as a Secret in the cluster.

## Consequences

- Secrets sit next to the manifests they belong to, and every change goes through a pull request.
- SOPS encrypts only the values, so the keys and the diff stay readable.
- Losing the age key loses every secret, so it lives off the NUC as well.
- Argo CD needs a plugin in its repo server, which adds an image to track.
- A new age key means encrypting every file again.
