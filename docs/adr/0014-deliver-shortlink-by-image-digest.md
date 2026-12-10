# 0014: Deliver shortlink by image digest

Status: accepted

This record covers which app shows the path from a commit to the cluster, and how a new image gets there. It is added with the `shortlink` app in #90.

## Context

- podinfo is a ready-made image, so it shows no build of my own, no database and no errors that I control.
- The SLO alerts of #91 need an app with request metrics and a database that can fail.
- Argo CD syncs only what main says, so a new image must change a file in this repo.
- Semver tags need a release step for each change in the app repo.
- Argo CD Image Updater writes the new image to Git as well, but it is one more controller with write access to this repo.

## Decision

shortlink, my own Go app on PostgreSQL, is the app that shows delivery, and podinfo stays only as a test of the generator and SOPS. Its Deployment pins the `main` tag by digest, and Renovate merges each new digest on its own after the lint check passes.

## Consequences

- A merge to main in the shortlink repo reaches the cluster with no manual step, through a pull request in this repo.
- A rollback is a revert of that pull request.
- The delay to the cluster depends on when Renovate runs, not on the image push.
- The CI of the shortlink repo is the only gate before the cluster, so its main takes only code that passed its tests.
- Renovate needs GitHub auto-merge, so the repo setting allows it.
