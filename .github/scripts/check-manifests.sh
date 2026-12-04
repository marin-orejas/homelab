#!/usr/bin/env bash
set -euo pipefail

runtime=${CONTAINER_RUNTIME:-docker}
kustomize_image=registry.k8s.io/kustomize/kustomize:v5.8.3@sha256:429eda4a1c76a7de458d0c4ca3ded9b5d764899ff6bdaeccc1d98b1b6ee873e4
kubeconform_image=ghcr.io/yannh/kubeconform:v0.8.0@sha256:faffaf43f95aa6425306e1ab8d6fcad72acb9049158f38e574c085ea1ec0f64e
# renovate: datasource=github-releases depName=k3s-io/k3s
kubernetes_version=1.37.2
crds_catalog='https://raw.githubusercontent.com/datreeio/CRDs-catalog/a156431e79b70bc42c4a280a90abc1d5f1045e69/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json'

kubeconform() {
    "$runtime" run --rm -i --security-opt label=disable -v "$PWD:/repo:ro" -w /repo "$kubeconform_image" \
        -strict -summary -kubernetes-version "$kubernetes_version" \
        -schema-location default -schema-location "$crds_catalog" "$@"
}

kustomize_build() {
    "$runtime" run --rm --security-opt label=disable -v "$PWD:/repo:ro" -w /repo \
        -v "$PWD/.github/scripts/ksops-stub.sh:/usr/local/bin/ksops:ro" \
        "$kustomize_image" build --enable-alpha-plugins --enable-exec "$1"
}

kubeconform kubernetes/bootstrap/*.yaml

mapfile -t dirs < <(find kubernetes -name kustomization.yaml -printf '%h\n' | sort)
for dir in "${dirs[@]}"; do
    echo "$dir"
    kustomize_build "$dir" | kubeconform -
done
