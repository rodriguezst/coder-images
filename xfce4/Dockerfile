ARG BASE_IMAGE=ghcr.io/rodriguezst/coder-images/ai-agents:ubuntu
FROM ${BASE_IMAGE}

USER root
SHELL ["/bin/bash", "-euo", "pipefail", "-c"]

RUN apt-get update && \
    apt-get install --yes --no-install-recommends --no-install-suggests \
      dbus-x11 \
      libdatetime-perl \
      openssl \
      ssl-cert \
      xfce4 \
      xfce4-goodies && \
    rm -rf /var/lib/apt/lists/*

# Coder mounts a persistent home over /home/coder, including its session files.
ENV XDG_CURRENT_DESKTOP=XFCE \
    XDG_SESSION_DESKTOP=xfce \
    XDG_SESSION_TYPE=x11

USER coder
