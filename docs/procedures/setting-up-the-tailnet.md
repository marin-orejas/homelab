# Setting up the tailnet

This page prepares the Tailscale tailnet for the NUC and stores its OAuth client secret with SOPS. It runs once before the first `site.yml` run with the `tailscale` role, as [ADR 0011](../adr/0011-reach-the-lab-through-tailscale.md) says.

## Prerequisites

- A Tailscale account with Owner or Admin rights in the tailnet.
- sops and the age key on the desktop, as [Encrypting a secret with SOPS](encrypting-a-secret-with-sops.md) shows.

## Procedure

1. Open Access controls in the Tailscale admin console, switch to the JSON editor, and add these keys right after the first `{`:

   ```json
   "tagOwners": {
     "tag:lab": ["autogroup:admin"],
   },
   "autoApprovers": {
     "routes": {
       "192.168.1.10/32": ["tag:lab"],
     },
   },
   ```

   The tag must exist before an OAuth client can use it, and the route of a `tag:lab` device needs no approval by hand.

2. Create an OAuth client on the Trust credentials page with Keys, Auth Keys, Write and the tag `tag:lab`. The console shows the secret a single time.

3. Store the secret in the password manager, next to the age key. A rebuild needs it.

4. Write the secret into the production inventory from the repo root. sops opens the decrypted file in the editor and encrypts it on save:

   ```bash
   sops edit ansible/inventory/production/group_vars/all.sops.yml
   ```

   The file holds a single line:

   ```yaml
   tailscale_auth_key: <secret>?ephemeral=false&preauthorized=true
   ```

   Here `<secret>` is the OAuth client secret, which starts with `tskey-client-`.

5. Run the host playbooks on the NUC, as [Running the host playbooks](running-the-host-playbooks.md) shows.

6. Install the Tailscale app on each client and sign in to the same tailnet.

7. Add `lab.makilele.com` as an exception under DNS over HTTPS in Firefox on each client. Firefox drops private addresses from DNS over HTTPS answers.

## Verification

- Open a lab name from a client on another network, for example on mobile data:

  ```bash
  curl -sI https://argocd.lab.makilele.com
  ```

  The output is similar to:

  ```text
  HTTP/2 200
  ```

## Additional resources

- [Tailscale OAuth clients](https://tailscale.com/kb/1215/oauth-clients)
- [Tailscale subnet routers](https://tailscale.com/kb/1019/subnets)
- [Tailscale auto approvers](https://tailscale.com/kb/1337/policy-syntax#autoapprovers)
