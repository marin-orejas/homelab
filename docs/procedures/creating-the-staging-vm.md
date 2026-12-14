# Creating the staging VM

The staging VM `staging-rhel` runs every host role before the NUC does. This page creates it on the Fedora desktop with KVM, up to the point where Ansible takes over.

## Prerequisites

- A Fedora desktop with hardware virtualization, 4 GiB of free RAM and 40 GiB of free disk.
- A Red Hat account that can download and register RHEL.

## Procedure

1. Install KVM, libvirt and `virt-install`:

   ```bash
   sudo dnf install libvirt-daemon-kvm libvirt-daemon-config-network qemu-img virt-install
   ```

2. Add your user to the `libvirt` group, so it can use the system instance of libvirt:

   ```bash
   sudo usermod -aG libvirt $USER
   ```

3. Create `~/.config/libvirt/libvirt.conf` with this line, so `virsh` uses the system instance by default:

   ```text
   uri_default = "qemu:///system"
   ```

4. Restart the desktop, so the new group applies and the libvirt sockets start.

5. Download the Red Hat Enterprise Linux 10.3 KVM Guest Image from the [Customer Portal](https://access.redhat.com/downloads/content/rhel) and note its SHA-256 checksum.

6. Check that the checksum matches the one on the portal:

   ```bash
   sha256sum ~/Downloads/rhel-10.3-x86_64-kvm.qcow2
   ```

7. Copy the image to the libvirt images folder. `cp` gives the copy the SELinux label `virt_image_t` of the folder, while `mv` keeps the label of your home folder:

   ```bash
   sudo cp ~/Downloads/rhel-10.3-x86_64-kvm.qcow2 /var/lib/libvirt/images/
   ```

8. Create an SSH key for the VM, with a passphrase:

   ```bash
   ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_staging-rhel -C staging-rhel
   ```

9. Create a private folder for the cloud-init files, outside the repo:

   ```bash
   mkdir -m 700 -p ~/vms/staging-rhel
   ```

10. Create a SHA-512 hash of the sudo password for the admin user:

    ```bash
    mkpasswd --method=sha-512
    ```

11. Create `~/vms/staging-rhel/user-data.yaml`. It adds the admin user, keeps SSH password login on as on the NUC, and turns cloud-init off after the first boot:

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

    `<user>` is the admin user, `<password-hash>` is the output of `mkpasswd`, and `<public-key>` is the content of `~/.ssh/id_ed25519_staging-rhel.pub`.

12. Create `~/vms/staging-rhel/meta-data.yaml` with the instance ID and the host name:

    ```yaml
    instance-id: staging-rhel
    local-hostname: staging-rhel
    ```

13. Copy the image to a new disk for the VM:

    ```bash
    sudo cp /var/lib/libvirt/images/rhel-10.3-x86_64-kvm.qcow2 /var/lib/libvirt/images/staging-rhel.qcow2
    ```

14. Grow the disk to 30 GiB. cloud-init grows the root partition to match at the first boot:

    ```bash
    sudo qemu-img resize /var/lib/libvirt/images/staging-rhel.qcow2 30G
    ```

15. Create a 10 GiB data disk for the k3s volumes:

    ```bash
    sudo qemu-img create -f qcow2 /var/lib/libvirt/images/staging-rhel-data.qcow2 10G
    ```

16. Create and start the VM with 2 vCPU, 4 GiB RAM, a data disk, UEFI with Secure Boot and the default NAT network:

    ```bash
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
      --cloud-init user-data=$HOME/vms/staging-rhel/user-data.yaml,meta-data=$HOME/vms/staging-rhel/meta-data.yaml \
      --graphics none \
      --noautoconsole
    ```

17. Show the address of the VM. It appears about 30 s after the start:

    ```bash
    virsh domifaddr staging-rhel
    ```

18. Add the VM to `~/.ssh/config`:

    ```text
    Host staging-rhel
        HostName <ip>
        User <user>
        IdentityFile ~/.ssh/id_ed25519_staging-rhel
        IdentitiesOnly yes
    ```

    `<ip>` is the address from `virsh domifaddr` without the `/24`.

19. Register the VM with Red Hat. `rhc` asks for the Red Hat login:

    ```bash
    ssh -t staging-rhel sudo rhc connect
    ```

20. Update the system:

    ```bash
    ssh -t staging-rhel sudo dnf update
    ```

21. Restart the VM, so it boots the new kernel:

    ```bash
    ssh -t staging-rhel sudo reboot
    ```

## Verification

- Show the release, CPU count, memory, root size, Secure Boot state and registration of the VM:

  ```bash
  ssh -t staging-rhel 'cat /etc/redhat-release; nproc; free -h; df -h /; mokutil --sb-state; sudo rhc status'
  ```

  The output is similar to:

  ```text
  Red Hat Enterprise Linux release 10.3 (Coughlan)
  2
                 total        used        free      shared  buff/cache   available
  Mem:           3.5Gi       562Mi       2.5Gi       8.8Mi       669Mi       2.9Gi
  Swap:             0B          0B          0B
  Filesystem      Size  Used Avail Use% Mounted on
  /dev/vda3        30G  2.3G   28G   8% /
  SecureBoot enabled
  Connection status for staging-rhel:

   [✓] Connected to Red Hat Subscription Management
    [✓] Content ... System has access to content
    [✓] Analytics ... Connected to Red Hat Lightspeed (formerly Insights)
    [✓] Remote Management ... The yggdrasil service is active
  ```

## Additional resources

- [virt-install](https://github.com/virt-manager/virt-manager/blob/main/man/virt-install.rst)
- [libvirt connection URIs](https://libvirt.org/uri.html)
- [cloud-init module reference](https://docs.cloud-init.io/en/latest/reference/modules.html)
- [cloud-init NoCloud data source](https://docs.cloud-init.io/en/latest/reference/datasources/nocloud.html)
- [Configuring and managing cloud-init for RHEL](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/10/html/configuring_and_managing_cloud-init_for_rhel/)
