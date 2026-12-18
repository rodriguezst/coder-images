# Coder workspace images

Personal workspace images for [Coder](https://coder.com/), built natively for
Linux **amd64 (x86_64)** and **arm64 (AArch64)** and published to GHCR.

## Images

| Image | Contents |
| --- | --- |
| `ghcr.io/rodriguezst/coder-images/base:ubuntu` | The unmodified upstream Coder Ubuntu base recipe: Docker Engine/CLI, Git, curl, jq, Python, build tools, and the `coder` user (UID 1000). |
| `ghcr.io/rodriguezst/coder-images/node:ubuntu` | Our base image plus **Node.js 24**, npm, and **GitHub CLI (`gh`)** from their publishers' signed apt repositories. |
| `ghcr.io/rodriguezst/coder-images/deepseek-harness:ubuntu` | Our Node image plus **DeepSeek Harness (`dsh`) 0.2.2-rc.5** and **pnpm 12.18.0**. |
| `ghcr.io/rodriguezst/coder-images/ai-agents:ubuntu` | Our Node image plus **Claude Code (`claude`)**, **OpenAI Codex (`codex`)**, and **Google Antigravity CLI (`agy`)**, installed with their official curl installers, plus **coder-progress-mcp 0.3.0** from its published binaries. |
| `ghcr.io/rodriguezst/coder-images/xfce4:ubuntu` | Our AI agents image plus the **XFCE4 desktop**, goodies, and **Selkies 2.3.0** browser streaming. |

Each derived image uses its parent target **built in the same workflow run**:
base → Node → AI agents → XFCE4, with DeepSeek Harness also derived from Node.
These builds do not derive from `codercom/enterprise-base` or previously published
parent tags.
Each image's tools are installed system-wide, so mounting a volume over
`/home/coder` does not hide them. No nvm or shell initialization is needed.
The Node major is fixed at 24; patch releases and gh update during rebuilds.
Harness and pnpm use exact versions in `deepseek-harness/Dockerfile`; update
those build arguments and rebuild to change their versions.
The AI agents image pins `CODER_PROGRESS_MCP_VERSION` in `ai-agents/Dockerfile`
and verifies the release's SHA-256 checksums for both supported architectures.
`coder-progress-mcp` is available on `PATH` as a CLI and stdio MCP server. Supply
`CODER_AGENT_URL`, `CODER_AGENT_TOKEN`, and `CODER_PROGRESS_APP_SLUG` at runtime;
see the [coder-progress-mcp documentation](https://github.com/rodriguezst/coder-progress-mcp)
for CLI usage and client configuration.

Use the Node image in the existing Terraform template:

```hcl
resource "docker_container" "workspace" {
  # Keep the template's other settings, including its home volume.
  image = "ghcr.io/rodriguezst/coder-images/node:ubuntu"
}
```

Remove the startup script's nvm installation/selection/symlink block and gh
download block after switching. Keep GitHub authentication and application setup
as needed. Existing nvm entries in a persistent `.bashrc` can still select the old
home-directory installation; remove those entries if you want the image's Node.
The Docker daemon is included, but the image does not start it automatically
under Coder's overridden entrypoint; retain the template's DinD startup logic.

For XFCE4 desktop setup and Selkies usage, see the
[XFCE4 image documentation](xfce4/README.md).

## Layout and upstream ownership

```text
base/                         Exact copy of coder/images/images/base/
node/Dockerfile               Node and gh image
deepseek-harness/Dockerfile   Harness and pnpm image derived from Node
ai-agents/Dockerfile          Claude Code, Codex, agy, and coder-progress-mcp from Node
xfce4/Dockerfile              XFCE4 and Selkies derived from AI agents
xfce4/README.md               Desktop setup, Coder integration, and standalone usage
xfce4/start-selkies           Foreground desktop session launcher
xfce4/smoke-test.sh           Offline desktop, web client, and shutdown checks
docker-bake.hcl               Base, Node, and derived image build dependencies
upstream.lock.json            Upstream commit, file hashes, and executable modes
scripts/sync-upstream.py      Checks and refreshes the upstream copy
scripts/smoke-test.sh         Native image checks, including an empty home mount
scripts/record-images.py      Records image digests and smoke test references
scripts/publish-images.sh     Combines tested platform digests into image tags
.github/workflows/build.yml   Build, test, and publish
.github/workflows/sync-upstream.yml
tests/                       Upstream synchronization regression tests
```

`base/` includes the upstream Dockerfile, Docker apt signing key
(`docker-archive-keyring.gpg`), apt source list (`docker.list`), README, and any
future supplementary files. They are copied byte-for-byte, including binary
keys. The root `LICENSE.md` is also copied unchanged from upstream.

The Ubuntu release is the default in the upstream Dockerfile, currently
`resolute` (26.04); we do not override it independently of `docker.list`.
The lock file links each copied file to one immutable upstream commit. Base
customizations are intentionally rejected by verification so synchronization
cannot silently overwrite local changes; make changes in the derived images instead.

## Build and publish automation

The **Build images** workflow runs:

- On changes to image recipes, scripts, tests, build configuration, or the workflow
  on `main`.
- On pull requests affecting those files, building and testing without publishing.
- Every Monday at **03:23 UTC**, with layer caching bypassed so package updates
  are installed even if the Dockerfiles have not changed.
- Manually from Actions, with an optional **no_cache** input.

The native runner matrix uses `ubuntu-24.04` for amd64 and
`ubuntu-24.04-arm` for arm64. The jobs run one at a time so they cannot race to
create a new GHCR package. Both runners build and test all five images without
QEMU. Platform images are uploaded by digest, then a final job publishes shared
tags only after **both architectures pass** their smoke tests. The final job
also verifies that each published manifest contains amd64 and arm64.

The workflows authenticate to `ghcr.io` using the repository's `GITHUB_TOKEN`;
no Docker Hub credentials or additional repository secrets are required. The
package source labels associate all packages with this repository. GitHub may
initially create GHCR packages as private even for a public repository: make
the packages public in their package settings for anonymous Coder pulls, or
configure registry credentials in the template. Native ARM runners require an
eligible GitHub-hosted runner plan (supported for public repositories).

Each image receives these tags:

- `ubuntu` and `latest`: the most recently successful published build.
- `sha-<full-git-sha>`: latest build from that source commit; scheduled rebuilds
  of unchanged source can refresh this tag.
- `build-<run-id>-<attempt>`: a tag unique to that workflow run and attempt.

Pin a tested image digest in deployment templates when exact reproducibility
matters. Build cache is isolated by image and architecture. Scheduled runs
refresh packages; manual `no_cache=true` does the same on demand.

## Automatic upstream updates

**Sync upstream base** runs daily at **02:17 UTC** and can also be started
manually. It resolves `coder/images`' `main` to an immutable commit, downloads
the complete `images/base/` directory and license, and verifies each Git blob.
It applies additions, changes, executable modes, and deletions only to our
copied files, then updates `upstream.lock.json`.

If the copied files changed, the workflow **commits directly to `main`** as
`github-actions[bot]` and dispatches a fresh uncached image build. An upstream
commit touching only unrelated images does not create a local commit. The
explicit dispatch is necessary because pushes made using `GITHUB_TOKEN` do not
trigger another push workflow. There is no separate token or PR approval step.
If branch protection later blocks bot pushes, adjust this workflow to open PRs
or permit the automation before relying on scheduled synchronization.

Local verification and synchronization use Python's standard library:

```bash
python3 scripts/sync-upstream.py --check   # Offline: verify the copied snapshot
python3 -m unittest discover -s tests -v
python3 scripts/sync-upstream.py           # Fetch and apply the current upstream
```

Set `GH_TOKEN` for authenticated GitHub API requests when running synchronization
locally, especially on shared networks with low unauthenticated rate limits.

## Local builds

With Docker and Buildx installed, build and load the native platform locally:

```bash
docker buildx bake --set '*.platform=linux/amd64' --load
# On ARM64, replace linux/amd64 with linux/arm64.
bash scripts/smoke-test.sh \
  ghcr.io/rodriguezst/coder-images/base:ubuntu \
  ghcr.io/rodriguezst/coder-images/node:ubuntu \
  ghcr.io/rodriguezst/coder-images/deepseek-harness:ubuntu \
  ghcr.io/rodriguezst/coder-images/ai-agents:ubuntu \
  ghcr.io/rodriguezst/coder-images/xfce4:ubuntu
```

## Credits and license

The base image is copied from **[coder/images](https://github.com/coder/images)**,
specifically its [Ubuntu base image](https://github.com/coder/images/tree/main/images/base).
Credit belongs to **Coder Technologies Inc. and the coder/images contributors**.
This repository is an independent derivative, not an official Coder release.
The upstream MIT license and copyright notice are preserved verbatim in
[LICENSE.md](LICENSE.md). The additional files in this repository are provided
under the same MIT license. Software installed inside the images retains its
own licenses.
