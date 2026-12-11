ARG BASE_IMAGE=ghcr.io/rodriguezst/coder-images/ai-agents:ubuntu
FROM ${BASE_IMAGE}

USER root
SHELL ["/bin/bash", "-euo", "pipefail", "-c"]

RUN apt-get update && \
    apt-get install --yes --no-install-recommends --no-install-suggests \
      dbus-x11 \
      fonts-dejavu-core \
      libasound2-plugins \
      libdatetime-perl \
      libegl-mesa0 \
      libegl1 \
      libgl1-mesa-dri \
      libglx-mesa0 \
      openssl \
      procps \
      pulseaudio-utils \
      ssl-cert \
      x11-xserver-utils \
      xauth \
      xfce4 \
      xfce4-goodies \
      xfonts-base \
      xvfb && \
    rm -rf /var/lib/apt/lists/*

ARG TARGETARCH
ARG SELKIES_VERSION=2.3.0

RUN case "$TARGETARCH" in \
      amd64) arch=x86_64; sha256=ff9a276e0396d4630eb2d54311bfda35bba62ca0bdb717cba520e755d1a42530 ;; \
      arm64) arch=aarch64; sha256=5c27fa6a4d2ebda71fa1ef6dbe1a9bcccd983ca177258ab423eb58463b635751 ;; \
      *) printf 'Unsupported Selkies architecture: %s\n' "$TARGETARCH" >&2; exit 1 ;; \
    esac && \
    download_dir="$(mktemp -d)" && \
    curl -fsSL --retry 3 --connect-timeout 10 --max-time 300 \
      "https://github.com/selkies-project/selkies/releases/download/${SELKIES_VERSION}/selkies-${SELKIES_VERSION}-${arch}-linux-gnu.tar.gz" \
      -o "$download_dir/selkies.tar.gz" && \
    printf '%s  %s\n' "$sha256" "$download_dir/selkies.tar.gz" | sha256sum --check --strict && \
    mkdir -p /opt/selkies && \
    tar -xzf "$download_dir/selkies.tar.gz" --no-same-owner --strip-components=1 -C /opt/selkies && \
    ln -s /opt/selkies/bin/selkies /usr/local/bin/selkies && \
    install -d -m 1777 /tmp/.X11-unix && \
    rm -rf "$download_dir" && \
    selkies --version && \
    selkies session --help > /dev/null

COPY --chmod=0755 start-selkies /usr/local/bin/start-selkies

# Coder mounts a persistent home over /home/coder, including its session files.
ENV XDG_CURRENT_DESKTOP=XFCE \
    XDG_SESSION_DESKTOP=xfce \
    XDG_SESSION_TYPE=x11 \
    SELKIES_WAYLAND=false \
    SELKIES_QUARANTINE_XDG=off \
    SELKIES_ENABLE_BASIC_AUTH=false \
    SELKIES_ENABLE_HTTPS=false

EXPOSE 8080

USER coder
CMD ["start-selkies"]
