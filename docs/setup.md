# Setup

This page covers the one-time manual steps that Git, Ansible and Argo CD cannot run on their own. Run these sections in order when building the lab from scratch.

## Installing RHEL on the NUC

Install RHEL 10.3 from a DVD USB stick with a network cable plugged in, because `Minimal Install` has no Wi-Fi support.

1. Enable Secure Boot in the NUC firmware setup.

2. Boot the USB stick and install RHEL with these settings:

   | Installer setting | Value |
   |---|---|
   | `Software Selection` | `Minimal Install` |
   | `Installation Destination` | NVMe disk, custom layout with LVM |
   | `/boot/efi` | 600 MiB, standard partition |
   | `/boot` | 2 GiB, XFS, standard partition |
   | `/` | 40 GiB, XFS, LVM volume `root` in volume group `rhel` |
   | `/var/lib/rancher` | 100 GiB, XFS, LVM volume `var_lib_rancher` |
   | Swap | None |
   | `Network & Host Name` | Host name `nuc-rhel`, cable with DHCP |
   | `Root Account` | Disabled |
   | `User Creation` | `<user>`, administrator |

   Here `<user>` is the admin user. About 95 GiB stays free in `rhel`.

3. Register the host, update packages and reboot into the new kernel:

   ```bash
   sudo rhc connect
   sudo dnf update
   sudo reboot
   ```

4. Install Wi-Fi support, connect with `--ask` to keep the password out of shell history, set the static address and disable Wi-Fi power saving:

   ```bash
   sudo dnf install NetworkManager-wifi
   sudo nmcli --ask device wifi connect <ssid> ifname wlo1 name home-wifi
   sudo nmcli connection modify home-wifi ipv4.method manual ipv4.addresses 192.168.1.10/24 ipv4.gateway 192.168.1.1 ipv4.dns 192.168.1.1 802-11-wireless.powersave disable
   sudo nmcli connection up home-wifi
   ```

   Here `<ssid>` is the Wi-Fi network name. Unplug the cable afterwards so wired DHCP does not change the default route.

5. On the desktop, create an SSH key with a passphrase and copy it to the NUC:

   ```bash
   ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_nuc-rhel -C nuc-rhel
   ssh-copy-id -i ~/.ssh/id_ed25519_nuc-rhel.pub <user>@192.168.1.10
   ```

6. Add `nuc-rhel` to `~/.ssh/config` on the desktop:

   ```text
   Host nuc-rhel
       HostName 192.168.1.10
       User <user>
       IdentityFile ~/.ssh/id_ed25519_nuc-rhel
       IdentitiesOnly yes
   ```

7. Verify release, Secure Boot, partitions, Wi-Fi and Red Hat registration:

   ```bash
   ssh -t nuc-rhel 'cat /etc/redhat-release; mokutil --sb-state; lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINTS; nmcli -g ipv4.addresses,802-11-wireless.powersave connection show home-wifi; sudo rhc status'
   ```

## Creating an optional staging VM

Create `staging-rhel` on the Fedora desktop only when you want a local KVM VM (2 vCPU, 4 GiB RAM, 10 GiB data disk) for testing risky host changes.

1. Install KVM and libvirt, join the `libvirt` group, set `uri_default = "qemu:///system"` in `~/.config/libvirt/libvirt.conf` and reboot the desktop:

   ```bash
   sudo dnf install libvirt-daemon-kvm libvirt-daemon-config-network qemu-img virt-install
   sudo usermod -aG libvirt "$USER"
   ```

2. Download the RHEL 10.3 KVM Guest Image from the Red Hat Customer Portal, check its `sha256sum`, and copy it with `cp` so SELinux sets `virt_image_t`:

   ```bash
   sha256sum ~/Downloads/rhel-10.3-x86_64-kvm.qcow2
   sudo cp ~/Downloads/rhel-10.3-x86_64-kvm.qcow2 /var/lib/libvirt/images/
   ```

3. Create the VM SSH key, cloud-init folder and SHA-512 password hash:

   ```bash
   ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_staging-rhel -C staging-rhel
   mkdir -m 700 -p ~/vms/staging-rhel
   mkpasswd --method=sha-512
   ```

4. Write `~/vms/staging-rhel/user-data.yaml` and `~/vms/staging-rhel/meta-data.yaml`:

   ```yaml
   #cloud-config
   users:
     - name: <user>
       groups: wheel
       lock_passwd: false
       hashed_passwd: "<password-hash>"
       ssh_authorized_keys:
         - <public-key>
   ssh_pwauth: true
   runcmd:
     - touch /etc/cloud/cloud-init.disabled
   ```

   ```yaml
   instance-id: staging-rhel
   local-hostname: staging-rhel
   ```

   Here `<password-hash>` is the output of `mkpasswd`, and `<public-key>` is `~/.ssh/id_ed25519_staging-rhel.pub`.

5. Create the 30 GiB system disk, the 10 GiB data disk and the VM:

   ```bash
   sudo cp /var/lib/libvirt/images/rhel-10.3-x86_64-kvm.qcow2 /var/lib/libvirt/images/staging-rhel.qcow2
   sudo qemu-img resize /var/lib/libvirt/images/staging-rhel.qcow2 30G
   sudo qemu-img create -f qcow2 /var/lib/libvirt/images/staging-rhel-data.qcow2 10G
   virt-install \
     --name staging-rhel \
     --osinfo rhel10-unknown \
     --vcpus 2 \
     --memory 4096 \
     --boot uefi \
     --import \
     --disk /var/lib/libvirt/images/staging-rhel.qcow2 \
     --disk /var/lib/libvirt/images/staging-rhel-data.qcow2 \
     --network network=default \
     --cloud-init user-data="$HOME/vms/staging-rhel/user-data.yaml",meta-data="$HOME/vms/staging-rhel/meta-data.yaml" \
     --graphics none \
     --noautoconsole
   ```

6. Find the VM address with `virsh domifaddr staging-rhel`, add `Host staging-rhel` to `~/.ssh/config`, then register, update and reboot:

   ```bash
   ssh -t staging-rhel 'sudo rhc connect && sudo dnf update && sudo reboot'
   ```

## Setting up AWS and OpenTofu

OpenTofu uses a single AWS Builder ID project in `eu-north-1`, without advanced features or a root user.

1. Sign up at `aws.amazon.com` with an AWS Builder ID and switch to the paid plan so the account stays open past 6 months. Add a passkey or second MFA and a recovery e-mail.

2. Install AWS CLI 2.32 or later and sign in to the `homelab` profile. OpenTofu reads `aws login` credentials directly, and each session lasts up to 12 h:

   ```bash
   sudo dnf install -y awscli2
   aws login --profile homelab
   aws configure set region eu-north-1 --profile homelab
   ```

3. Create the state bucket from `tofu/terraform.tf`, enable versioning and expire noncurrent versions after 90 days:

   ```bash
   aws s3api create-bucket --profile homelab --bucket makilele-homelab-state --region eu-north-1 --create-bucket-configuration LocationConstraint=eu-north-1
   aws s3api put-bucket-versioning --profile homelab --bucket makilele-homelab-state --versioning-configuration Status=Enabled
   aws s3api put-bucket-lifecycle-configuration --profile homelab --bucket makilele-homelab-state --lifecycle-configuration '{"Rules":[{"ID":"expire-old-versions","Status":"Enabled","Filter":{},"NoncurrentVersionExpiration":{"NoncurrentDays":90}}]}'
   ```

4. Add `/etc/yum.repos.d/opentofu.repo` without `sslcacert` or the second `gpgkey` URL, which fail on Fedora 45, and install OpenTofu:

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
   sudo dnf install -y --repo=opentofu tofu
   ```

5. Create a Cloudflare Account API token with Edit zone DNS and Zone Read on `makilele.com`, generate a state passphrase of at least 16 characters, and store it in Bitwarden.

6. Write `~/.config/homelab/tofu.env` with mode `600`, then initialise and check the plan:

   ```bash
   install -D -m 600 /dev/null ~/.config/homelab/tofu.env
   ```

   ```bash
   CLOUDFLARE_API_TOKEN=<dns-token>
   TF_VAR_state_passphrase=<passphrase>
   TF_VAR_budget_email=<e-mail>
   ```

   ```bash
   set -a && . ~/.config/homelab/tofu.env && set +a
   tofu -chdir=tofu init
   tofu -chdir=tofu plan
   ```

   Here `<dns-token>` is the Cloudflare token, `<passphrase>` is the state passphrase, and `<e-mail>` receives AWS budget alerts.

## Setting up Tailscale

1. In the Tailscale admin console under Access controls (JSON), add `tagOwners` for `tag:lab` and `autoApprovers` for `192.168.1.10/32`:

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

2. Create an OAuth client under Trust credentials with Keys, Auth Keys, Write and `tag:lab`. Store the secret in Bitwarden.

3. Save the secret in the production inventory with SOPS, then run the host playbooks as in [Operations](operations.md):

   ```bash
   sops edit ansible/inventory/production/group_vars/all.sops.yml
   ```

   ```yaml
   tailscale_auth_key: <secret>?ephemeral=false&preauthorized=true
   ```

   Here `<secret>` starts with `tskey-client-`.

4. Install Tailscale on each client and add `lab.makilele.com` as a Firefox DNS over HTTPS exception. On Android 17, allow "Nearby devices" for the browser.

5. Verify access from another network:

   ```bash
   curl -sI https://argocd.lab.makilele.com
   ```

## Setting up phone alerts

Alertmanager and Healthchecks.io share a single Telegram bot.

1. Send `/newbot` to `@BotFather` in Telegram, then open a chat with the new bot and send `/start`.

2. Read the chat ID without storing the token in shell history:

   ```bash
   read -rs TELEGRAM_TOKEN
   curl -s "https://api.telegram.org/bot${TELEGRAM_TOKEN}/getUpdates" | jq '{ok, description, ids: [.result[]? | (.message // .my_chat_member).chat.id] | unique}'
   unset TELEGRAM_TOKEN
   ```

3. Encrypt `bot-token` and quoted `chat-id` in `kubernetes/infrastructure/monitoring/alertmanager-telegram.sops.yaml` with SOPS, see [Operations](operations.md).

4. Create a Healthchecks.io check with a 1 min period and 5 min grace time. Add a Webhook integration using `GET` to `https://api.telegram.org/bot<token>/sendMessage?chat_id=<chat-id>&text=<message>`.

   Here `<token>` is the bot token, `<chat-id>` is the chat ID from step 2, and `<message>` is the URL-encoded alert text.

5. Encrypt the check's `ping-url` in `kubernetes/infrastructure/monitoring/alertmanager-healthchecks.sops.yaml`.

6. After Argo CD syncs, send a test alert and confirm Healthchecks.io shows `up`:

   ```bash
   kubectl -n monitoring exec alertmanager-kube-prometheus-stack-alertmanager-0 -c alertmanager -- \
     amtool alert add alertname=TestAlert severity=warning \
     --annotation=summary="Test from amtool" --alertmanager.url=http://localhost:9093
   ```

## Accessing and bootstrapping the cluster

Run these steps once after the first `site.yml` run on `nuc-rhel`. Keep the age private key from Bitwarden at `~/.config/sops/age/keys.txt` with mode `600`.

1. Install kubectl in the k3s minor version and copy the kubeconfig from `nuc-rhel`. The next commands replace an existing `~/.kube/config`:

   ```bash
   sudo dnf install kubernetes1.37-client
   ssh -t nuc-rhel 'sudo install -m 600 -o "$USER" -g "$USER" /etc/rancher/k3s/k3s.yaml ~/k3s.yaml'
   mkdir -p -m 700 ~/.kube
   scp nuc-rhel:k3s.yaml ~/.kube/config
   ssh nuc-rhel rm k3s.yaml
   kubectl config set-cluster default --server=https://192.168.1.10:6443
   chmod 600 ~/.kube/config
   kubectl get nodes
   ```

2. Create the `argocd` namespace and the `sops-age` Secret before installing Argo CD:

   ```bash
   kubectl create namespace argocd
   kubectl -n argocd create secret generic sops-age \
     --from-file=keys.txt="$HOME/.config/sops/age/keys.txt"
   ```

3. Install Argo CD with the chart version from `kubernetes/bootstrap/argocd.yaml`, then apply the root Application:

   ```bash
   helm install argocd argo-cd --repo https://argoproj.github.io/argo-helm \
     --version <version> --namespace argocd \
     --values kubernetes/bootstrap/argocd/values.yaml --wait
   kubectl apply -f kubernetes/bootstrap/root.yaml
   ```

   Here `<version>` is the `targetRevision` of the `argo-cd` chart. The release name must stay `argocd` so Argo CD adopts the same objects.

4. Read the initial admin password and log in at `https://argocd.lab.makilele.com`, or through `kubectl -n argocd port-forward svc/argocd-server 8080:443`. Change the password, save it in Bitwarden, and delete the initial Secret:

   ```bash
   kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d; echo
   kubectl -n argocd delete secret argocd-initial-admin-secret
   ```

5. Check that every Application reaches `Synced` and `Healthy`:

   ```bash
   kubectl -n argocd get applications
   ```
