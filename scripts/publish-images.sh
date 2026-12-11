#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 2 ]]; then
  echo "Usage: $0 IMAGE_PREFIX DIGEST_DIRECTORY" >&2
  exit 2
fi

image_prefix="$1"
digest_directory="$2"
: "${GITHUB_SHA:?GITHUB_SHA is required}"
: "${GITHUB_RUN_ID:?GITHUB_RUN_ID is required}"
: "${GITHUB_RUN_ATTEMPT:?GITHUB_RUN_ATTEMPT is required}"

for image in base node deepseek-harness ai-agents xfce4; do
  sources=()
  shopt -s nullglob
  digest_files=("$digest_directory/$image/"*)
  if [[ ${#digest_files[@]} -ne 2 ]]; then
    echo "Expected two platform digests for $image, got ${#digest_files[@]}" >&2
    exit 1
  fi
  for digest_file in "${digest_files[@]}"; do
    digest="$(basename "$digest_file")"
    if [[ ! "$digest" =~ ^[a-f0-9]{64}$ ]]; then
      echo "Invalid digest filename: $digest" >&2
      exit 1
    fi
    sources+=("$image_prefix/$image@sha256:$digest")
  done

  docker buildx imagetools create \
    --tag "$image_prefix/$image:ubuntu" \
    --tag "$image_prefix/$image:latest" \
    --tag "$image_prefix/$image:sha-$GITHUB_SHA" \
    --tag "$image_prefix/$image:build-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT" \
    "${sources[@]}"

  docker buildx imagetools inspect --raw "$image_prefix/$image:ubuntu" \
    | python3 -c '
import json, sys
index = json.load(sys.stdin)
platforms = {
    (item.get("platform", {}).get("os"), item.get("platform", {}).get("architecture"))
    for item in index.get("manifests", [])
}
assert {( "linux", "amd64"), ("linux", "arm64")} <= platforms, platforms
print("Verified multiarch manifest: linux/amd64 and linux/arm64")
'

  if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
    printf -- '- `%s/%s:ubuntu` (amd64 + arm64)\n' "$image_prefix" "$image" \
      >> "$GITHUB_STEP_SUMMARY"
    printf -- '  - Build tag: `%s/%s:build-%s-%s`\n' \
      "$image_prefix" "$image" "$GITHUB_RUN_ID" "$GITHUB_RUN_ATTEMPT" \
      >> "$GITHUB_STEP_SUMMARY"
  fi
done
