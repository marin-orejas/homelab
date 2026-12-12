# Setting up AWS for OpenTofu

This page opens the AWS account, signs in the AWS CLI and makes the S3 bucket for the encrypted OpenTofu state. It runs once, before the first `tofu init`, as [ADR 0016](../adr/0016-keep-the-state-and-the-backups-in-aws-s3.md) says.

## Procedure

1. Sign up at aws.amazon.com. The sign-up makes a project account in an AWS organisation, owned by an AWS Builder ID, in a Region it picks from the contact address.

2. Add a passkey to the Builder ID sign-in, and store the sign-in and the passkey in Bitwarden.

3. Upgrade the account to the paid plan in the console. A free plan account closes after 6 months, with its backups.

4. Activate advanced features in AWS Settings, under Projects, Actions, Explore advanced features. Use a new e-mail address for the root user of the management account, e.g. a Gmail address with `+aws-root`.

   Activation cannot be reversed. It makes the organisation mine, but the `RegionFloor` SCP stays and allows only the project Region, `us-east-1` and `us-west-2`.

5. Set the password of the management root user with "Forgot your password?" on the root sign-in page. The activation sets no password.

6. Add a passkey to the management root user, and store the sign-in and the passkey in Bitwarden. The root user is only for recovery.

7. Install the AWS CLI from the Fedora repositories. `aws login` needs version 2.32 or later:

   ```bash
   sudo dnf install -y awscli2
   ```

8. Sign in the CLI with the Builder ID, and choose the project account in the browser:

   ```bash
   aws login --profile homelab
   aws configure set region eu-north-1 --profile homelab
   ```

   The keys last up to 12 hours. After that, `aws login --profile homelab` signs in again.

9. Add a profile for OpenTofu to `~/.aws/config`. OpenTofu cannot read the `login_session` setting, so this profile asks the AWS CLI for the keys of `homelab`:

   ```ini
   [profile homelab-tofu]
   credential_process = aws configure export-credentials --profile homelab --format process
   region = eu-north-1
   ```

10. Create the state bucket named in the `backend` block of `tofu/terraform.tf`:

    ```bash
    aws s3api create-bucket --profile homelab --bucket <bucket> --region eu-north-1 --create-bucket-configuration LocationConstraint=eu-north-1
    ```

    Here `<bucket>` is the bucket name from the `backend` block. Bucket names are global across AWS, so the name starts with the domain.

11. Turn on versioning, so an older state can be restored:

    ```bash
    aws s3api put-bucket-versioning --profile homelab --bucket <bucket> --versioning-configuration Status=Enabled
    ```

12. Expire old state versions and lock files after 90 days:

    ```bash
    aws s3api put-bucket-lifecycle-configuration --profile homelab --bucket <bucket> --lifecycle-configuration '{"Rules":[{"ID":"expire-old-versions","Status":"Enabled","Filter":{},"NoncurrentVersionExpiration":{"NoncurrentDays":90}}]}'
    ```

## Verification

- Check that the OpenTofu profile gets the keys of the project account:

  ```bash
  aws sts get-caller-identity --profile homelab-tofu --query Arn --output text
  ```

  The output is similar to:

  ```text
  arn:aws:sts::<account-id>:assumed-role/AccountFullAccessRole/<session>
  ```

## Additional resources

- [Sign in to the new AWS experience](https://docs.aws.amazon.com/accounts/latest/reference/sign-in-new.html)
- [Activate advanced features](https://docs.aws.amazon.com/accounts/latest/reference/activate-advanced-features.html)
- [Set the root user password of the management account](https://docs.aws.amazon.com/accounts/latest/reference/set-root-user-password-management-account.html)
- [SCPs and RCPs for projects](https://docs.aws.amazon.com/accounts/latest/reference/scps-and-rcps-for-projects.html)
- [Login for AWS local development using console credentials](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sign-in.html)
- [OpenTofu S3 backend](https://opentofu.org/docs/language/settings/backends/s3/)
