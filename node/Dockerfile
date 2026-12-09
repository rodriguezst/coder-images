ARG BASE_IMAGE=ghcr.io/rodriguezst/coder-images/base:ubuntu
FROM ${BASE_IMAGE}

USER root

ARG NODE_MAJOR=24

# Use the publishers' signed apt repositories. NodeSource's nodistro packages
# support both amd64 and arm64 without depending on Ubuntu's Node release.
RUN install -d -m 0755 /etc/apt/keyrings && \
    curl --fail --silent --show-error --location --retry 3 \
      https://deb.nodesource.com/gpgkey/nodesource-repo.gpg.key \
      --output /etc/apt/keyrings/nodesource.asc && \
    curl --fail --silent --show-error --location --retry 3 \
      https://cli.github.com/packages/githubcli-archive-keyring.gpg \
      --output /etc/apt/keyrings/githubcli.gpg && \
    chmod 0644 /etc/apt/keyrings/nodesource.asc /etc/apt/keyrings/githubcli.gpg && \
    printf 'deb [signed-by=/etc/apt/keyrings/nodesource.asc] https://deb.nodesource.com/node_%s.x nodistro main\n' \
      "$NODE_MAJOR" > /etc/apt/sources.list.d/nodesource.list && \
    printf '%s\n' \
      'deb [signed-by=/etc/apt/keyrings/githubcli.gpg] https://cli.github.com/packages stable main' \
      > /etc/apt/sources.list.d/github-cli.list && \
    apt-get update && \
    apt-get install --yes --no-install-recommends "nodejs=$NODE_MAJOR.*" gh && \
    rm -rf /var/lib/apt/lists/*

USER coder

RUN node --version && npm --version && gh --version
