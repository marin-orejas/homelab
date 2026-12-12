# Setting up OpenTofu on the desktop

This page installs OpenTofu and creates the Cloudflare token and the state passphrase it needs. It runs once, before the first `tofu init`, as [ADR 0016](../adr/0016-keep-the-state-and-the-backups-in-aws-s3.md) says.

## Prerequisites

- The AWS CLI signed in and the state bucket made, as [Setting up AWS for OpenTofu](setting-up-aws-for-opentofu.md) shows.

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

3. Create a Cloudflare Account API token from the Edit zone DNS template, with Zone Read added and the zone as the only resource.

4. Generate a passphrase of at least 16 characters, and store it next to the age key. Without it the state is lost.

5. Create the environment file outside the repo, with mode `600`, and write these lines into it:

   ```bash
   install -D -m 600 /dev/null ~/.config/homelab/tofu.env
   ```

   ```bash
   CLOUDFLARE_API_TOKEN=<dns-token>
   TF_VAR_state_passphrase=<passphrase>
   TF_VAR_budget_email=<e-mail>
   ```

   `<dns-token>` comes from step 3, `<passphrase>` from step 4, and `<e-mail>` is the address for the AWS budget alerts.

6. Load the environment file and initialise OpenTofu:

   ```bash
   set -a && . ~/.config/homelab/tofu.env && set +a
   tofu -chdir=tofu init
   ```

## Verification

- Compare the code with Cloudflare, which needs the AWS sign-in, the token and the passphrase:

  ```bash
  tofu -chdir=tofu plan
  ```

  The output is similar to:

  ```text
  No changes. Your infrastructure matches the configuration.
  ```

## Additional resources

- [Installing OpenTofu on RPM-based Linux](https://opentofu.org/docs/intro/install/rpm/)
- [OpenTofu state and plan encryption](https://opentofu.org/docs/language/state/encryption/)
