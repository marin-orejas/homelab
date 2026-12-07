#!/usr/bin/env bash
set -euo pipefail

runtime=${CONTAINER_RUNTIME:-docker}
tofu_image=ghcr.io/opentofu/opentofu:1.13.11@sha256:5223c0208298aa2af371ed072cb2401b60823c5508e56060d0b89d60c19a691f

"$runtime" run --rm --security-opt label=disable -v "$PWD/tofu:/src:ro" --entrypoint sh "$tofu_image" -c '
    mkdir /tmp/tofu && cp /src/*.tf /src/.terraform.lock.hcl /tmp/tofu/ && cd /tmp/tofu &&
    tofu fmt -check -diff &&
    tofu init -backend=false -lockfile=readonly -input=false -no-color &&
    tofu validate -no-color
'
