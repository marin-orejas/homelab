# 0012: Use kube-prometheus-stack and Loki

Status: accepted

This record covers how the lab collects metrics and logs. It is added with the `kube-prometheus-stack` app in #88.

## Context

- The NUC is a single node, so metrics and logs share its RAM with the apps.
- Most charts, guides and job ads assume Prometheus, the Prometheus Operator and Grafana.
- VictoriaMetrics uses less RAM, but it is a second set of tools to learn next to the Prometheus objects that charts ship.
- Elasticsearch indexes the full text of each log line and needs several GB of RAM. Loki indexes only labels and keeps the lines compressed on disk.

## Decision

kube-prometheus-stack runs Prometheus, Grafana and the Prometheus Operator. Loki stores the pod logs that Alloy collects, and dashboards and rules are files in Git.

## Consequences

- Prometheus picks up the ServiceMonitor and PodMonitor objects that charts such as CloudNativePG ship, with no extra config.
- Grafana shows metrics and logs side by side, with the same labels.
- A rebuild brings back every dashboard and rule from Git.
- Grafana keeps no state, so a change in its UI is lost at the next restart.
- node-exporter needs host access, so the `monitoring` namespace runs with no Pod Security limit.
- Loki has no full-text index, so a search over many days of logs is slow.
