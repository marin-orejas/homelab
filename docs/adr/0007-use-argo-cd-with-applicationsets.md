# 0007: Use Argo CD with ApplicationSets

Status: accepted

This record covers how the objects in the cluster get there and stay as Git says. It is added with the Argo CD bootstrap in #59.

## Context

- Every object in the cluster should come from Git, and a change by hand should be undone.
- Argo CD and Flux are the 2 common GitOps tools. Argo CD has a web UI that shows the sync state and the diff of each app.
- A new folder in `kubernetes/` should become an app without a hand-written Application.
- The repo is public, so Argo CD reads it without credentials.

## Decision

Argo CD syncs the cluster from `kubernetes/` on main and manages itself. ApplicationSets with a Git directory generator turn each folder under `infrastructure/` and `apps/` into an Application.

## Consequences

- Self-heal undoes changes by hand, so Git is the only way to change the cluster.
- A new app is a new folder and a pull request.
- Argo CD is installed once by hand with Helm, and the bootstrap page records that step.
- A broken change to Argo CD can stop its own sync, and the fix is then a Helm run by hand.
- Flux is not used, because the lab keeps a single GitOps tool.
