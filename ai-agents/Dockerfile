ARG BASE_IMAGE=ghcr.io/rodriguezst/coder-images/node:ubuntu
FROM ${BASE_IMAGE} AS installers

USER root
SHELL ["/bin/bash", "-euo", "pipefail", "-c"]

# Keep CI settings, installer caches, and root's shell configuration in this
# stage. Each official installer runs without a terminal or readable stdin.
ENV CI=1

# Claude's native installer writes a versioned binary under the installer's
# home. Copy the executable itself so no launcher points into /root or coder's
# mounted home. https://code.claude.com/docs/en/setup
RUN curl -fsSL --retry 3 --connect-timeout 10 --max-time 120 \
      https://claude.ai/install.sh -o /tmp/install-claude.sh && \
    timeout 10m bash /tmp/install-claude.sh latest < /dev/null && \
    install -D -m 0755 "$(readlink -f "$HOME/.local/bin/claude")" /opt/ai-agents/bin/claude

# Retain the complete Codex package, including its adjacent runtime resources.
# These are installation-only overrides; runtime configuration stays in ~/.codex.
# https://github.com/openai/codex/blob/main/scripts/install/install.sh
RUN curl -fsSL --retry 3 --connect-timeout 10 --max-time 120 \
      https://chatgpt.com/codex/install.sh -o /tmp/install-codex.sh && \
    CODEX_NON_INTERACTIVE=1 \
    CODEX_INSTALL_DIR=/opt/ai-agents/bin \
    CODEX_HOME=/opt/ai-agents/codex \
      timeout 10m sh /tmp/install-codex.sh < /dev/null

# Google's native CLI installer supports a custom binary directory.
# https://antigravity.google/docs/cli/getting-started
RUN curl -fsSL --retry 3 --connect-timeout 10 --max-time 120 \
      https://antigravity.google/cli/install.sh -o /tmp/install-agy.sh && \
    timeout 10m bash /tmp/install-agy.sh --dir /opt/ai-agents/bin < /dev/null && \
    chmod -R a+rX /opt/ai-agents

ARG TARGETARCH
ARG CODER_PROGRESS_MCP_VERSION=0.3.0

# Use the release binary for the image architecture and verify its checksum.
# Like the agents, keep it outside the workspace's mounted home directory.
RUN case "$TARGETARCH" in \
      amd64|arm64) ;; \
      *) echo "Unsupported architecture: $TARGETARCH" >&2; exit 1 ;; \
    esac && \
    release_url="https://github.com/rodriguezst/coder-progress-mcp/releases/download/v${CODER_PROGRESS_MCP_VERSION}" && \
    asset="coder-progress-mcp-linux-${TARGETARCH}" && \
    download_dir="$(mktemp -d)" && \
    curl -fsSL --retry 3 --connect-timeout 10 --max-time 120 \
      "$release_url/$asset" -o "$download_dir/$asset" && \
    curl -fsSL --retry 3 --connect-timeout 10 --max-time 120 \
      "$release_url/checksums.txt" -o "$download_dir/checksums.txt" && \
    (cd "$download_dir" && sha256sum --check --ignore-missing checksums.txt) && \
    install -D -m 0755 "$download_dir/$asset" /opt/ai-agents/bin/coder-progress-mcp && \
    rm -rf "$download_dir"

FROM ${BASE_IMAGE}

USER root
SHELL ["/bin/bash", "-euo", "pipefail", "-c"]

COPY --from=installers /opt/ai-agents /opt/ai-agents

RUN for executable in claude codex agy coder-progress-mcp; do \
      ln -s "/opt/ai-agents/bin/$executable" "/usr/local/bin/$executable"; \
    done

USER coder

RUN claude --version && codex --version && agy --version && coder-progress-mcp --help
