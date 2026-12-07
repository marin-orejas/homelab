# Setting up OpenTofu on the desktop

This page installs OpenTofu, makes the R2 bucket for its encrypted state, and creates the 2 tokens it needs. It runs once, before the first `tofu init`, as [ADR 0009](../adr/0009-manage-outside-resources-with-opentofu.md) says.

## Prerequisites

- R2 turned on in the Cloudflare account. R2 asks for a payment method, also on the free tier.

## Procedure

1. Add the OpenTofu RPM repository. This is the file from the OpenTofu docs without the `sslcacert` line and the second `gpgkey` URL, which fail on Fedora 45:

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

2. Install OpenTofu from this repository only, because the Fedora package is too old:

   ```bash
   sudo dnf install -y --repo=opentofu tofu
   ```

3. Create the R2 bucket named in the `backend` block of `tofu/terraform.tf`, with the location Automatic.

4. Create an R2 Account API token with Object Read & Write on this bucket only. The dashboard shows its keys and the S3 endpoint a single time.

5. Create a Cloudflare Account API token from the Edit zone DNS template, with Zone Read added and the zone as the only resource.

6. Generate a passphrase of at least 16 characters, and store it next to the age key. Without it the state is lost.

7. Create the environment file outside the repo, with mode `600`, and write these lines into it:

   ```bash
   install -D -m 600 /dev/null ~/.config/homelab/tofu.env
   ```

   ```bash
   AWS_ACCESS_KEY_ID=<access-key-id>
   AWS_SECRET_ACCESS_KEY=<secret-access-key>
   AWS_ENDPOINT_URL_S3=https://<account-id>.r2.cloudflarestorage.com
   CLOUDFLARE_API_TOKEN=<dns-token>
   TF_VAR_state_passphrase=<passphrase>
   ```

   The first 3 values come from step 4, `<dns-token>` from step 5 and `<passphrase>` from step 6.

8. Load the environment file and initialise OpenTofu:

   ```bash
   set -a && . ~/.config/homelab/tofu.env && set +a
   tofu -chdir=tofu init
   ```

## Verification

- Compare the code with Cloudflare, which needs both tokens and the passphrase:

  ```bash
  tofu -chdir=tofu plan
  ```

  The output is similar to:

  ```text
  No changes. Your infrastructure matches the configuration.
  ```

## Additional resources

- [Installing OpenTofu on RPM-based Linux](https://opentofu.org/docs/intro/install/rpm/)
- [OpenTofu S3 backend](https://opentofu.org/docs/language/settings/backends/s3/)
- [OpenTofu state and plan encryption](https://opentofu.org/docs/language/state/encryption/)
- [R2 S3 API compatibility](https://developers.cloudflare.com/r2/api/s3/api/)
