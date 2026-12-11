variable "IMAGE_PREFIX" {
  default = "ghcr.io/rodriguezst/coder-images"
}

variable "REVISION" {
  default = "local"
}

group "default" {
  targets = ["base", "node", "deepseek-harness", "ai-agents", "xfce4"]
}

target "_common" {
  platforms = ["linux/amd64", "linux/arm64"]
  labels = {
    "org.opencontainers.image.source"   = "https://github.com/rodriguezst/coder-images"
    "org.opencontainers.image.revision" = REVISION
    "org.opencontainers.image.licenses" = "MIT"
  }
}

target "base" {
  inherits   = ["_common"]
  context    = "./base"
  dockerfile = "ubuntu.Dockerfile"
  tags       = ["${IMAGE_PREFIX}/base:ubuntu"]
}

target "node" {
  inherits   = ["_common"]
  context    = "./node"
  dockerfile = "Dockerfile"
  tags       = ["${IMAGE_PREFIX}/node:ubuntu"]
  args = {
    BASE_IMAGE = "workspace-base"
    NODE_MAJOR = "24"
  }
  # Use the base target from this build, including for pull requests. This never
  # falls back to Coder's published image or an older base from our registry.
  contexts = {
    workspace-base = "target:base"
  }
}

target "deepseek-harness" {
  inherits   = ["_common"]
  context    = "./deepseek-harness"
  dockerfile = "Dockerfile"
  tags       = ["${IMAGE_PREFIX}/deepseek-harness:ubuntu"]
  args = {
    BASE_IMAGE = "workspace-node"
  }
  # Include this run's Node and gh packages in the Harness image too.
  contexts = {
    workspace-node = "target:node"
  }
}

target "ai-agents" {
  inherits   = ["_common"]
  context    = "./ai-agents"
  dockerfile = "Dockerfile"
  tags       = ["${IMAGE_PREFIX}/ai-agents:ubuntu"]
  args = {
    BASE_IMAGE = "workspace-node"
  }
  contexts = {
    workspace-node = "target:node"
  }
}

target "xfce4" {
  inherits   = ["_common"]
  context    = "./xfce4"
  dockerfile = "Dockerfile"
  tags       = ["${IMAGE_PREFIX}/xfce4:ubuntu"]
  args = {
    BASE_IMAGE = "workspace-ai-agents"
  }
  contexts = {
    workspace-ai-agents = "target:ai-agents"
  }
}
