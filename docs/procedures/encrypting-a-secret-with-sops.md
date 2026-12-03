# Encrypting a secret with SOPS

This page encrypts a Kubernetes Secret with SOPS on the desktop, so that it can go into `kubernetes/`. Argo CD decrypts it in the cluster with KSOPS, as [ADR 0008](../adr/0008-use-sops-with-age.md) says.

## Prerequisites

- age on the desktop, from the Fedora repos.
- sops on the desktop. Fedora has no package, so the binary comes from the sops GitHub release, checked against its `checksums.txt` and installed in `~/.local/bin`.
- The age private key from the password manager in `~/.config/sops/age/keys.txt`, with mode `600`.

## Procedure

1. Write the Secret in plain form, in a file whose name ends in `.sops.yaml`, so that the rule in `.sops.yaml` matches it:

   ```yaml
   ---
   apiVersion: v1
   kind: Secret
   metadata:
     name: <name>
   type: Opaque
   stringData:
     <key>: <value>
   ```

   Here `<name>` is the name of the Secret, and `<key>` and `<value>` are its data. The file is `<name>.sops.yaml` in the app folder.

2. Encrypt the values in place. Never commit the file before this step, because gitleaks does not catch a value that does not look like a key:

   ```bash
   sops --encrypt --in-place <folder>/<name>.sops.yaml
   ```

   Here `<folder>` is the app folder, for example `kubernetes/infrastructure/podinfo`.

3. List the file in a KSOPS generator, in `<folder>/secret-generator.yaml`:

   ```yaml
   ---
   apiVersion: viaduct.ai/v1
   kind: ksops
   metadata:
     name: <name>
     annotations:
       config.kubernetes.io/function: |
         exec:
           path: ksops
   files:
     - ./<name>.sops.yaml
   ```

4. Add the generator to `<folder>/kustomization.yaml`:

   ```yaml
   generators:
     - secret-generator.yaml
   ```

## Verification

- Count the encrypted lines. The count is 1 per value, plus 1 for the `mac` that SOPS adds:

  ```bash
  grep -c 'ENC\[' <folder>/<name>.sops.yaml
  ```

  The output is similar to:

  ```text
  2
  ```

- Decrypt the file with the local key, to show that the key in the cluster can decrypt it too:

  ```bash
  sops --decrypt <folder>/<name>.sops.yaml
  ```

## Additional resources

- [SOPS documentation](https://getsops.io/docs/)
- [SOPS releases](https://github.com/getsops/sops/releases)
- [KSOPS](https://github.com/viaduct-ai/kustomize-sops)
