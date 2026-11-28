# Installing RHEL on the NUC

The NUC `nuc-rhel` is the production host of the lab. This page installs RHEL 10.3 on it from the DVD, up to the point where Ansible takes over.

## Prerequisites

- A USB stick with the RHEL 10.3 DVD ISO from the [Customer Portal](https://access.redhat.com/downloads/content/rhel).
- A network cable for the first boot, because `Minimal Install` has no Wi-Fi support.
- A Red Hat account that can download and register RHEL.

## Procedure

1. Check that Secure Boot is on in the firmware setup of the NUC.

2. Boot the NUC from the USB stick with the cable plugged in, and install RHEL with these settings:

   | Installer setting | Value |
   |---|---|
   | `Software Selection` | `Minimal Install` |
   | `Installation Destination` | The NVMe disk, custom layout with LVM |
   | `/boot/efi` | 600 MiB, standard partition |
   | `/boot` | 2 GiB, XFS, standard partition |
   | `/` | 40 GiB, XFS, LVM volume `root` in the volume group `rhel` |
   | `/var/lib/rancher` | 100 GiB, XFS, LVM volume `var_lib_rancher` |
   | Swap | None |
   | `Network & Host Name` | Host name `nuc-rhel`, cable with DHCP |
   | `Root Account` | Disabled |
   | `User Creation` | `<user>`, with `Make this user administrator` |

   `<user>` is the admin user. The rest of the volume group, about 95 GiB, stays free for later volumes.

3. Register the NUC with Red Hat. `rhc` asks for the Red Hat login:

   ```bash
   sudo rhc connect
   ```

4. Update the system:

   ```bash
   sudo dnf update
   ```

5. Restart the NUC, so it boots the new kernel:

   ```bash
   sudo reboot
   ```

6. Install Wi-Fi support for NetworkManager:

   ```bash
   sudo dnf install NetworkManager-wifi
   ```

7. Connect to the Wi-Fi network. `--ask` makes `nmcli` ask for the password, so it stays out of the shell history:

   ```bash
   sudo nmcli --ask device wifi connect <ssid> ifname wlo1 name home-wifi
   ```

   `<ssid>` is the name of the Wi-Fi network.

8. Set the static address and turn off Wi-Fi power saving:

   ```bash
   sudo nmcli connection modify home-wifi ipv4.method manual ipv4.addresses 192.168.1.10/24 ipv4.gateway 192.168.1.1 ipv4.dns 192.168.1.1 802-11-wireless.powersave disable
   ```

9. Apply the new settings:

   ```bash
   sudo nmcli connection up home-wifi
   ```

10. Unplug the cable. While it is plugged in, the wired DHCP profile changes the default route.

11. On the desktop, create an SSH key for the NUC, with a passphrase:

    ```bash
    ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_nuc-rhel -C nuc-rhel
    ```

12. Copy the public key from the desktop to the NUC:

    ```bash
    ssh-copy-id -i ~/.ssh/id_ed25519_nuc-rhel.pub <user>@192.168.1.10
    ```

13. On the desktop, add the NUC to `~/.ssh/config`:

    ```text
    Host nuc-rhel
        HostName 192.168.1.10
        User <user>
        IdentityFile ~/.ssh/id_ed25519_nuc-rhel
        IdentitiesOnly yes
    ```

## Verification

- Show the release, Secure Boot state, disk layout, Wi-Fi settings and registration of the NUC:

  ```bash
  ssh -t nuc-rhel 'cat /etc/redhat-release; mokutil --sb-state; lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINTS; nmcli -g ipv4.addresses,802-11-wireless.powersave connection show home-wifi; sudo rhc status'
  ```

  The output is similar to:

  ```text
  Red Hat Enterprise Linux release 10.3 (Coughlan)
  SecureBoot enabled
  NAME                       SIZE FSTYPE      MOUNTPOINTS
  nvme0n1                  238.5G
  ├─nvme0n1p1                600M vfat        /boot/efi
  ├─nvme0n1p2                  2G xfs         /boot
  └─nvme0n1p3              235.9G LVM2_member
    ├─rhel-root               40G xfs         /
    └─rhel-var_lib_rancher   100G xfs         /var/lib/rancher
  192.168.1.10/24
  disable
  Connection status for nuc-rhel:

   [✓] Connected to Red Hat Subscription Management
    [✓] Content ... System has access to content
    [✓] Analytics ... Connected to Red Hat Lightspeed (formerly Insights)
    [✓] Remote Management ... The yggdrasil service is active
  ```

## Additional resources

- [Interactively installing RHEL from installation media](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/10/html/interactively_installing_rhel_from_installation_media/)
- [Configuring and managing networking](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/10/html/configuring_and_managing_networking/)
- [nmcli](https://networkmanager.dev/docs/api/latest/nmcli.html)
