# Creating the OpenTofu state bucket

This page installs OpenTofu on the desktop and makes the R2 bucket that holds the encrypted state. It runs once, before the first `tofu init`, as [ADR 0009](../adr/0009-manage-outside-resources-with-opentofu.md) says.

## Prerequisites

- R2 turned on in the Cloudflare account. R2 asks for a payment method, also on the free tier.

## Procedure

1. Add the OpenTofu RPM repository. The file is the one from the OpenTofu docs without the `sslcacert` line and the second `gpgkey` URL, which both fail on Fedora 45:

   ```bash
   sudo tee /etc/yum.repos.d/opentofu.repo >/dev/null <<'EOF'
   [opentofu]
   name=opentofu
   baseurl=https://packages.opentofu.org/opentofu/tofu/rpm_any/rpm_any/$basearch
   repo_gpgcheck=0
   gpgcheck=1
   enabled=1
   gpgkey=https://get.opentofu.org/opentofu.gpg
   sslverify=1
   metadata_expire=300
   EOF
   ```

2. Install OpenTofu from this repository only. The Fedora package is older than the `required_version` in `tofu/terraform.tf`, and dnf picks it when the OpenTofu repository fails:

   ```bash
   sudo dnf install -y --repo=opentofu tofu
   ```

3. Create the bucket in the Cloudflare dashboard, under R2 Object Storage and Create bucket. The name is `bucket` from the `backend` block in `tofu/terraform.tf`, and the location is Automatic.

4. Create an Account API token under R2 Object Storage and Manage API tokens, with the Object Read & Write permission on this bucket only. The dashboard shows the Access Key ID, the Secret Access Key and the S3 endpoint a single time. The token value on the same screen is for the Cloudflare API and is not needed.

5. Generate a passphrase of at least 16 characters in the password manager, and store it next to the age key. Without it the state cannot be decrypted, and no one can recover it.

6. Create the environment file outside the repo, with mode `600`:

   ```bash
   install -D -m 600 /dev/null ~/.config/homelab/tofu.env
   ```

7. Write the token, the endpoint and the passphrase into `~/.config/homelab/tofu.env`:

   ```bash
   AWS_ACCESS_KEY_ID=<access-key-id>
   AWS_SECRET_ACCESS_KEY=<secret-access-key>
   AWS_ENDPOINT_URL_S3=https://<account-id>.r2.cloudflarestorage.com
   TF_VAR_state_passphrase=<passphrase>
   ```

   Here `<access-key-id>` and `<secret-access-key>` come from the R2 API token, `<account-id>` is the Cloudflare account ID from the S3 endpoint, and `<passphrase>` is the passphrase from step 5.

8. Load the environment file into the shell:

   ```bash
   set -a && . ~/.config/homelab/tofu.env && set +a
   ```

9. Initialise OpenTofu with the R2 backend:

   ```bash
   tofu -chdir=tofu init
   ```

## Verification

- Initialise OpenTofu again, to show that it reaches the bucket with the token:

  ```bash
  tofu -chdir=tofu init
  ```

  The output is similar to:

  ```text
  Successfully configured the backend "s3"! OpenTofu will automatically
  use this backend unless the backend configuration changes.
  ...
  OpenTofu has been successfully initialized!
  ```

## Additional resources

- [Installing OpenTofu on RPM-based Linux](https://opentofu.org/docs/intro/install/rpm/)
- [OpenTofu S3 backend](https://opentofu.org/docs/language/settings/backends/s3/)
- [OpenTofu state and plan encryption](https://opentofu.org/docs/language/state/encryption/)
- [R2 S3 API compatibility](https://developers.cloudflare.com/r2/api/s3/api/)
