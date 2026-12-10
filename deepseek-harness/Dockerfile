ARG BASE_IMAGE=ghcr.io/rodriguezst/coder-images/node:ubuntu
FROM ${BASE_IMAGE}

USER root

ARG DEEPSEEK_HARNESS_VERSION=0.2.2-rc.5
ARG PNPM_VERSION=12.18.0

# Keep the runtime outside /home/coder: Coder mounts a persistent home volume
# over that directory. pnpm manages plugins in the user's persistent profile.
RUN node -e 'const [major, minor] = process.versions.node.split(".").map(Number); process.exit(major === 24 && minor >= 9 ? 0 : 1)' && \
    npm install --global --prefix /usr/local \
      "pnpm@${PNPM_VERSION}" \
      "@deepseek-ai/dsh@${DEEPSEEK_HARNESS_VERSION}" && \
    test "$(dsh --version)" = "$DEEPSEEK_HARNESS_VERSION" && \
    test "$(pnpm --version)" = "$PNPM_VERSION" && \
    npm cache clean --force

USER coder

RUN dsh --version && pnpm --version && gh --version
