# shortlink burns its error budget

This runbook applies to the `ShortlinkErrorBudgetBurnFast` and `ShortlinkErrorBudgetBurnSlow` alerts.

## Meaning

shortlink answers too many requests with a 5xx status. At the fast rate the 30-day error budget is gone in about 2 days, and at the slow rate in 5 days.

## Impact

Some or all short links do not redirect, and new links fail to save.

## Diagnosis

1. Show the pods. A pod that is not ready points to the pod, and `kubectl -n shortlink describe pod <pod>` shows why:

   ```bash
   kubectl -n shortlink get pods
   ```

2. Show the errors from the last hour. An error that names the connection points to the database or the network:

   ```bash
   kubectl -n shortlink logs deployment/shortlink --since=1h | grep '"level":"ERROR"'
   ```

3. Show the last changes. A change from just before the first error is the likely cause:

   ```bash
   git fetch
   git log -5 --format='%h %ci %s' origin/main -- kubernetes/apps/shortlink
   ```

## Mitigation

- A pod is not ready: delete it, and Kubernetes starts a new one. The database keeps its data:

  ```bash
  kubectl -n shortlink delete pod <pod>
  ```

- A change broke it: revert its commit on a branch and open a pull request. Argo CD undoes a fix made with kubectl:

  ```bash
  git switch -c fix/shortlink-revert origin/main
  git revert --no-edit <commit>
  ```

Here `<pod>` and `<commit>` come from the output of the diagnosis.

## Verification

- Show the active shortlink alerts. An empty list means that the problem is fixed:

  ```bash
  kubectl -n monitoring exec alertmanager-kube-prometheus-stack-alertmanager-0 -c alertmanager -- \
    amtool alert query 'alertname=~"Shortlink.*"' --alertmanager.url=http://localhost:9093
  ```

  The slow alert needs up to 30 minutes without errors to clear.
