# XFCE4 desktop and Selkies

The `xfce4` image derives from `ai-agents` and uses the desktop package selection
from [Coder's Ubuntu desktop recipe](https://github.com/coder/images/blob/main/images/desktop/ubuntu.Dockerfile):
`dbus-x11`, `libdatetime-perl`, `openssl`, `ssl-cert`, `xfce4`, and `xfce4-goodies`.
It keeps the `coder` user and sets X11/XFCE session defaults at image level, not
in the home directory.

Selkies is installed from the project's
[native release bundle](https://github.com/selkies-project/selkies/releases/tag/2.3.0).
Both architectures use **2.3.0**, with SHA-256 checksums pinned in
[Dockerfile](Dockerfile). Update the version and both checksums together when upgrading.
The complete bundle lives in `/opt/selkies`, outside the persistent home, and
includes the web client, Xvfb, PulseAudio, D-Bus, and input interposers. The image
also installs the distribution's Xvfb so Coder's module recognizes it as ready.
The bundled session launcher runs as `coder`; no runtime download or Python
virtual environment is needed.

## In Coder

Use `ghcr.io/rodriguezst/coder-images/xfce4:ubuntu` for the workspace container,
and add the [Selkies registry module](https://github.com/coder/registry/tree/main/registry/selkies-project/modules/selkies)
to the template:

```hcl
module "selkies" {
  count               = data.coder_workspace.me.start_count
  source              = "registry.coder.com/selkies-project/selkies/coder"
  version             = "1.0.0"
  agent_id            = coder_agent.main.id
  desktop_environment = "xfce"
  install_selkies     = false
}
```

Adjust resource names to match the template. The module starts `selkies session`
as the workspace user, listens on loopback port **8080**, and creates an
owner-only Coder app with a `/api/health` check. Coder handles authentication and
HTTPS; Selkies streams over the proxied WebSocket without STUN/TURN ports.
Do not also start a second copy from the agent's startup script. Coder overrides
the container entrypoint, so the module, not the image's default command, owns
startup. Give the container at least **1 GiB of shared memory** (`shm_size = 1024`
for Terraform's Docker container resource).

## Standalone startup

The default command is `start-selkies`, which runs `selkies session --session=xfce`
in the foreground as `coder`. Selkies itself starts and supervises the X11 display,
desktop, private D-Bus buses, and audio server, and stops its children on SIGTERM.
Session settings persist in the mounted home (`SELKIES_QUARANTINE_XDG=off`).
The launcher accepts additional Selkies options; upstream `SELKIES_*` environment
variables also work. There is no custom entrypoint, so normal workspace commands
can still replace the default command.

For local access through a port published **only on the Docker host's loopback**:

```bash
docker run --rm --init --shm-size=1g \
  -p 127.0.0.1:8080:8080 \
  ghcr.io/rodriguezst/coder-images/xfce4:ubuntu start-selkies --public
```

Open `http://localhost:8080`. `--public` permits Docker's port forwarding into the
container; the host binding above still restricts access to the local machine.
The image defaults to loopback-only HTTP without Selkies authentication, matching
Coder's module. **Never expose this unauthenticated desktop directly to a network**:
it grants the workspace's passwordless-sudo access. For remote standalone access,
use an authenticated HTTPS reverse proxy or enable Selkies' HTTPS and basic auth
with `SELKIES_ENABLE_HTTPS=true`, `SELKIES_ENABLE_BASIC_AUTH=true`, and
`SELKIES_BASIC_AUTH_PASSWORD_FILE` pointing to a mounted secret. Browser video,
clipboard, and microphone features require HTTPS or a localhost secure context.

The native smoke test starts a real XFCE session and its audio server with an
empty mounted home and no external network, checks the health endpoint and
embedded web client, then verifies that SIGTERM cleans up the session processes.
