#!/usr/bin/env bash
set -euo pipefail

test "$(id -un)" = coder
test "$(id -u)" = 1000
test "$XDG_CURRENT_DESKTOP" = XFCE
test "$XDG_SESSION_TYPE" = x11
for executable in startxfce4 xfce4-session xfce4-terminal dbus-run-session claude codex agy Xvfb selkies start-selkies; do
  command -v "$executable"
done
selkies --version
selkies session --help > /dev/null

log="$(mktemp)"
start-selkies > "$log" 2>&1 &
pid=$!
cleanup() {
  kill -TERM "$pid" 2>/dev/null || true
  wait "$pid" || true
  rm -f "$log"
}
trap 'cleanup' EXIT

ready=false
for ((attempt = 0; attempt < 60; attempt++)); do
  if curl --noproxy '*' -fsS http://127.0.0.1:8080/api/health > /dev/null \
    && pgrep -u "$(id -u)" -x xfce4-session > /dev/null \
    && pgrep -u "$(id -u)" -x pulseaudio > /dev/null; then
    ready=true
    break
  fi
  if ! kill -0 "$pid" 2>/dev/null; then
    break
  fi
  sleep 1
done
if [[ "$ready" != true ]]; then
  cat "$log" >&2
  exit 1
fi
curl --noproxy '*' -fsS http://127.0.0.1:8080/ -o /tmp/selkies-index.html
test -s /tmp/selkies-index.html

kill -TERM "$pid"
for ((attempt = 0; attempt < 30; attempt++)); do
  if ! kill -0 "$pid" 2>/dev/null; then
    wait "$pid"
    if pgrep -u "$(id -u)" -x 'xfce4-session|pulseaudio|Xvfb' > /dev/null; then
      printf 'Selkies left session processes running after shutdown\n' >&2
      exit 1
    fi
    exit 0
  fi
  sleep 1
done
printf 'Selkies did not stop within 30 seconds\n' >&2
cat "$log" >&2
exit 1
