# 0011: Reach the lab through Tailscale

Status: accepted

This record covers how I reach the lab names away from home. It is added with the `tailscale` role in #80.

## Context

- No port of the lab is open to the internet, and nothing is until it has TLS and auth.
- The lab names point to `192.168.1.10` in public DNS, so a client away from home needs a route to that address.
- A port forward on the router exposes the Argo CD login to the whole internet.
- Cloudflare Tunnel ends TLS at Cloudflare and needs Cloudflare Access in front of each name for auth.

## Decision

The NUC joins a Tailscale tailnet and advertises its own address as a subnet route. Ansible joins it with an OAuth client secret from a SOPS file.

## Consequences

- The same names and the same Let's Encrypt certificate work on the LAN and away from home.
- Only devices in my tailnet reach the NUC, and the router keeps every port closed.
- Each client needs the Tailscale app.
- The tailnet policy and the OAuth client live in the Tailscale console, outside Git.
- The OAuth client secret does not expire, so a leaked secret works until I delete the client.
