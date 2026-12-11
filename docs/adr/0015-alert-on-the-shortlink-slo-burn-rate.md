# 0015: Alert on the shortlink SLO burn rate

Status: accepted

This record covers how the lab measures shortlink availability and when it alerts. It is added with the SLO rules in #91.

## Context

- A pod alert says that something broke, not how much of it the users of the app feel.
- shortlink counts its requests in `http_requests_total` by handler and status code, and it answers 500 when the database fails.
- A single error threshold either fires on every short spike or fires too late.
- Pyrra and Sloth generate burn-rate rules, but each is one more tool to run and learn (dropped on 7 December 2026).

## Decision

shortlink has an availability SLO of 99.5% of requests without a 5xx answer over 30 days. A hand-written PrometheusRule records the error ratio and alerts on the multi-window burn rates of the Google SRE Workbook: 14.4 over 1 h and 5 min, and 6 over 6 h and 30 min.

## Consequences

- The fast alert fires when 2% of the 30-day error budget goes in 1 h, and the slow one when 5% goes in 6 h.
- The short window ends each alert a few minutes after the errors stop.
- Prometheus keeps 30 days of data, about 4 GB at the rate measured on 11 December 2026.
- With no traffic the ratio has no value, so no alert fires and the dashboard shows no data.
- The ratio comes from the app, so it misses the requests that reach no pod. The pod alerts of kube-prometheus-stack cover that case.
