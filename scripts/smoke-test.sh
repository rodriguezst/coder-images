#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 2 ]]; then
  echo "Usage: $0 BASE_IMAGE NODE_IMAGE" >&2
  exit 2
fi

docker run --rm --entrypoint bash "$1" -euo pipefail -c '
  test "$(id -un)" = coder
  test "$(id -u)" = 1000
  test -r /usr/share/keyrings/docker-archive-keyring.gpg
  for executable in git curl jq sudo docker dockerd; do
    command -v "$executable"
  done
  docker --version
'

# An empty mounted home must not hide either runtime. This matches the Coder
# template, which mounts a persistent volume over /home/coder.
docker run --rm \
  --mount type=tmpfs,destination=/home/coder,tmpfs-mode=1777 \
  --entrypoint bash "$2" -euo pipefail -c '
    test "$(id -un)" = coder
    case "$(node --version)" in
      v24.*) ;;
      *) echo "Expected Node.js 24" >&2; exit 1 ;;
    esac
    npm --version
    gh --version
    docker --version
  '
