#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 5 ]]; then
  echo "Usage: $0 BASE_IMAGE NODE_IMAGE DEEPSEEK_HARNESS_IMAGE AI_AGENTS_IMAGE XFCE4_IMAGE" >&2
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

# Verify the native agents, including resolved symlink targets, without a home
# installation, network access, terminal, or credentials. A prompt must not hang CI.
docker run --rm \
  --network none \
  --mount type=tmpfs,destination=/home/coder,tmpfs-mode=1777 \
  --entrypoint bash "$4" -euo pipefail -c '
    test "$(id -un)" = coder
    test "$(id -u)" = 1000
    node --version
    gh --version
    for executable in claude codex agy; do
      executable_path="$(readlink -f "$(command -v "$executable")")"
      case "$executable_path" in
        /opt/ai-agents/*) ;;
        *) echo "$executable must resolve to the image installation" >&2; exit 1 ;;
      esac
      test -x "$executable_path"
      timeout 30s "$executable" --version < /dev/null
      timeout 30s "$executable" --help > /dev/null < /dev/null
    done
  '

# The Harness image must work as coder even with no files in the home volume.
# Exercise the CLIs as the workspace user; no credentials or network are needed.
docker run --rm \
  --network none \
  --mount type=tmpfs,destination=/home/coder,tmpfs-mode=1777 \
  --entrypoint bash "$3" -euo pipefail -c '
    test "$(id -un)" = coder
    test "$(id -u)" = 1000
    node -e '\''const [major, minor] = process.versions.node.split(".").map(Number); process.exit(major === 24 && minor >= 9 ? 0 : 1)'\''
    for executable in node npm npx gh pnpm pnpx dsh; do
      executable_path="$(command -v "$executable")"
      case "$executable_path" in
        /home/*) echo "$executable must be installed outside the home volume" >&2; exit 1 ;;
      esac
    done
    npm --version
    gh --version
    pnpm --version
    dsh --version
    dsh --help > /dev/null
    docker --version
  '

docker run --rm \
  --network none \
  --mount type=tmpfs,destination=/home/coder,tmpfs-mode=1777 \
  --entrypoint bash "$5" -euo pipefail -c '
    test "$(id -un)" = coder
    test "$(id -u)" = 1000
    test "$XDG_CURRENT_DESKTOP" = XFCE
    test "$XDG_SESSION_TYPE" = x11
    for executable in startxfce4 xfce4-session xfce4-terminal dbus-run-session claude codex agy; do
      command -v "$executable"
    done
    dbus-run-session -- bash -c '\''test -n "$DBUS_SESSION_BUS_ADDRESS"'\''
  '
