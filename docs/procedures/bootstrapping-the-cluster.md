# Bootstrapping the cluster

This page installs Argo CD on the NUC by hand, once, and hands it the root app. After that, Argo CD manages itself and every object in the cluster from `kubernetes/` on main.

## Prerequisites

- kubectl on the desktop with access to the cluster, as [Accessing the cluster from the desktop](accessing-the-cluster-from-the-desktop.md) shows.
- Helm on the desktop.
- The repo on the desktop, on main.
- The age private key from the password manager in `~/.config/sops/age/keys.txt` on the desktop, with mode `600`.

## Procedure

1. Create the namespace for Argo CD:

   ```bash
   kubectl create namespace argocd
   ```

2. Store the age private key as the Secret `sops-age`. The repo server mounts it at start and fails to start without it:

   ```bash
   kubectl -n argocd create secret generic sops-age \
     --from-file=keys.txt="$HOME/.config/sops/age/keys.txt"
   ```

3. Install Argo CD with Helm, in the chart version that `kubernetes/bootstrap/argocd.yaml` pins:

   ```bash
   helm install argocd argo-cd --repo https://argoproj.github.io/argo-helm \
     --version <version> --namespace argocd \
     --values kubernetes/bootstrap/argocd/values.yaml --wait
   ```

   Here `<version>` is the `targetRevision` of the chart source in that file. The release name must be `argocd`, so that Argo CD takes over the same objects.

4. Hand the root app to Argo CD. It creates the other Applications from `kubernetes/bootstrap/`:

   ```bash
   kubectl apply -f kubernetes/bootstrap/root.yaml
   ```

5. Show the initial admin password:

   ```bash
   kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d; echo
   ```

6. Open a tunnel to the Argo CD UI. The UI is reachable only this way:

   ```bash
   kubectl -n argocd port-forward svc/argocd-server 8080:443
   ```

7. Open `https://localhost:8080`, accept the self-signed certificate, and log in as `admin` with the initial password.

8. Set a new admin password in User Info, Update Password, and store it in the password manager.

9. Delete the initial admin secret, because it holds the first password in plain text:

   ```bash
   kubectl -n argocd delete secret argocd-initial-admin-secret
   ```

## Verification

- List the Applications:

  ```bash
  kubectl -n argocd get applications
  ```

  The output is similar to:

  ```text
  NAME     SYNC STATUS   HEALTH STATUS
  argocd   Synced        Healthy
  root     Synced        Healthy
  ```

## Additional resources

- [Argo CD getting started](https://argo-cd.readthedocs.io/en/stable/getting_started/)
- [Cluster bootstrapping](https://argo-cd.readthedocs.io/en/stable/operator-manual/cluster-bootstrapping/)
- [Argo CD Helm chart](https://github.com/argoproj/argo-helm/tree/main/charts/argo-cd)
- [KSOPS Argo CD integration](https://github.com/viaduct-ai/kustomize-sops#argo-cd-integration-)
