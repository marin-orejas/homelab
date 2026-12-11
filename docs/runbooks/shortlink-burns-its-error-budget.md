# shortlink burns its error budget

This runbook applies to the `ShortlinkErrorBudgetBurnFast` and `ShortlinkErrorBudgetBurnSlow` alerts.

## Meaning

shortlink answers too many requests with a 5xx status. At the fast rate the 30-day error budget is gone in about 2 days, and at the slow rate in 5 days.

## Impact

Some or all short links do not redirect, and new links fail to save.

## Diagnosis

1. Show the app and database pods:

   ```bash
   kubectl -n shortlink get pods
   ```

2. Show the state of the database cluster:

   ```bash
   kubectl -n shortlink get cluster shortlink-db
   ```

   The output is similar to:

   ```text
   NAME           AGE   INSTANCES   READY   STATUS                     PRIMARY
   shortlink-db   2d    1           1       Cluster in healthy state   shortlink-db-1
   ```

3. Show the errors that the app logged in the last 15 minutes:

   ```bash
   kubectl -n shortlink logs deployment/shortlink --since=15m | grep '"level":"ERROR"'
   ```

## Mitigation

1. Show the events of the database cluster when it is not healthy, and fix the cause they name:

   ```bash
   kubectl -n shortlink describe cluster shortlink-db
   ```

2. Revert the last Renovate digest pull request when the errors started with its image, as [ADR 0014](../adr/0014-deliver-shortlink-by-image-digest.md) says.

## Verification

- Show the error ratio of the last 5 minutes. It is `0` when no request fails:

  ```bash
  kubectl get --raw '/api/v1/namespaces/monitoring/services/kube-prometheus-stack-prometheus:http-web/proxy/api/v1/query?query=shortlink:http_errors:ratio_rate5m' | jq -r '.data.result[0].value[1]'
  ```
