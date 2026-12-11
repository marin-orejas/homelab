# Lab heartbeat is missing

This runbook applies when Healthchecks.io sends a Telegram message that the lab check is down.

## Meaning

Healthchecks.io had no ping for 6 minutes. The ping comes from the Watchdog alert, so Prometheus, Alertmanager, k3s, the NUC or its internet link has stopped.

## Impact

No alert from the cluster reaches the phone. shortlink and the web UIs may be down too.

## Diagnosis

1. Show whether the NUC answers and k3s runs:

   ```bash
   ssh nuc-rhel systemctl is-active k3s
   ```

2. Show the node and the monitoring pods:

   ```bash
   kubectl get nodes
   kubectl -n monitoring get pods
   ```

3. Show whether Alertmanager has the Watchdog alert:

   ```bash
   kubectl -n monitoring exec alertmanager-kube-prometheus-stack-alertmanager-0 -c alertmanager -- \
     amtool alert query alertname=Watchdog --alertmanager.url=http://localhost:9093
   ```

## Mitigation

1. Power on the NUC if it does not answer on the LAN or over Tailscale.

2. Start k3s if it is not active:

   ```bash
   ssh -t nuc-rhel sudo systemctl start k3s
   ```

3. Show the events of a monitoring pod that is not `Running`, and fix the cause they name:

   ```bash
   kubectl -n monitoring describe pod <pod>
   ```

   Here `<pod>` is the pod from step 2 of the diagnosis.

## Verification

- Open the check in Healthchecks.io. It shows `up` again, and the Telegram integration sends a message that the check is up.
