#!/usr/bin/env bash
set -euo pipefail

runtime=${CONTAINER_RUNTIME:-docker}
tofu_image=ghcr.io/opentofu/opentofu:1.13.14@sha256:ed9dfb73fcce0b08e68c94c1584287b7b8a089c8a29be2d6330c4f6e2bee4ce8

"$runtime" run --rm --security-opt label=disable -v "$PWD/tofu:/src:ro" --entrypoint sh "$tofu_image" -c '
    mkdir /tmp/tofu && cp /src/*.tf /src/.terraform.lock.hcl /tmp/tofu/ && cd /tmp/tofu &&
    tofu fmt -check -diff &&
    tofu init -backend=false -lockfile=readonly -input=false -no-color &&
    tofu validate -no-color
'
