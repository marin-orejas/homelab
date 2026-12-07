# 0010: Route the lab with Gateway API on Traefik

Status: accepted

This record covers how services in the cluster get trusted HTTPS names on the LAN. It is added with the wildcard certificate in #79.

## Context

- k3s bundles Traefik, which serves both the Ingress API and Gateway API.
- The Ingress API gets no new features, and Gateway API is its successor. ingress-nginx, the most common Ingress controller, is retired.
- No port of the lab is open to the internet, so a public CA can check a name only through DNS.

## Decision

The bundled Traefik routes every service through a single Gateway with a wildcard certificate. cert-manager gets the certificate from Let's Encrypt with a DNS-01 challenge in the Cloudflare zone.

## Consequences

- A new service needs only an HTTPRoute, with no new certificate or DNS record.
- Browsers trust the names without a private CA on each device.
- Traefik stays the one k3s ships and upgrades. Argo CD sets its options through a HelmChartConfig.
- The Gateway listeners use the Traefik ports 8000 and 8443, while clients use 80 and 443.
- A Cloudflare token with DNS Edit on the whole zone sits in the cluster.
