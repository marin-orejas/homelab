# Accessing the cluster from the desktop

This page sets up kubectl on the desktop with the kubeconfig that k3s writes on the NUC. Run it once after the first `site.yml` run on `nuc-rhel`.

## Prerequisites

- k3s on `nuc-rhel`, installed as [Running the host playbooks](running-the-host-playbooks.md) shows.
- The host `nuc-rhel` in `~/.ssh/config` on the desktop.

## Procedure

1. Install kubectl in the minor version of k3s, because kubectl supports only one minor version above or below the cluster:

   ```bash
   sudo dnf install kubernetes1.37-client
   ```

2. Copy the kubeconfig into the home folder on the NUC, owned by the SSH user. k3s writes it for root only:

   ```bash
   ssh -t nuc-rhel 'sudo install -m 600 -o "$USER" -g "$USER" /etc/rancher/k3s/k3s.yaml ~/k3s.yaml'
   ```

3. Create the kubectl folder on the desktop, open only to the desktop user:

   ```bash
   mkdir -p -m 700 ~/.kube
   ```

   The next step replaces an existing `~/.kube/config`.

4. Copy the kubeconfig to the desktop:

   ```bash
   scp nuc-rhel:k3s.yaml ~/.kube/config
   ```

5. Delete the copy on the NUC:

   ```bash
   ssh nuc-rhel rm k3s.yaml
   ```

6. Point the cluster entry to the NUC. k3s writes `127.0.0.1`, which works only on the node itself:

   ```bash
   kubectl config set-cluster default --server=https://192.168.1.10:6443
   ```

7. Make the kubeconfig readable only by the desktop user, because it holds the admin certificate of the cluster:

   ```bash
   chmod 600 ~/.kube/config
   ```

## Verification

- List the nodes from the desktop:

  ```bash
  kubectl get nodes
  ```

  The output is similar to:

  ```text
  NAME       STATUS   ROLES                AGE   VERSION
  nuc-rhel   Ready    control-plane,etcd   12m   v1.37.2+k3s1
  ```

## Additional resources

- [Cluster access](https://docs.k3s.io/cluster-access)
- [Version skew policy](https://kubernetes.io/releases/version-skew-policy/)
