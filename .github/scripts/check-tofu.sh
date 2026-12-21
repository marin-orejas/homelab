#!/usr/bin/env bash
set -euo pipefail

runtime=${CONTAINER_RUNTIME:-docker}
tofu_image=ghcr.io/opentofu/opentofu:1.13.12@sha256:3e0947935fed2fbb8c996e9b299634bb38975b210d53b0bacc7a31dd3db5dd73

"$runtime" run --rm --security-opt label=disable -v "$PWD/tofu:/src:ro" --entrypoint sh "$tofu_image" -c '
    mkdir /tmp/tofu && cp /src/*.tf /src/.terraform.lock.hcl /tmp/tofu/ && cd /tmp/tofu &&
    tofu fmt -check -diff &&
    tofu init -backend=false -lockfile=readonly -input=false -no-color &&
    tofu validate -no-color
'
