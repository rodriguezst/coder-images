#!/usr/bin/env python3
"""Record tested image inputs using only compact digest environment variables."""

import os
from pathlib import Path
import re


IMAGES = ("base", "node", "deepseek-harness", "ai-agents", "xfce4")


def main():
    publish = os.environ["PUBLISH"] == "true"
    prefix = os.environ["IMAGE_PREFIX"]
    references = []
    digests = []
    for name in IMAGES:
        key = name.upper().replace("-", "_")
        image = f"{prefix}/{name}"
        reference = f"{image}:latest"
        if publish:
            digest = os.environ.get(f"{key}_DIGEST", "")
            if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
                raise ValueError(f"Missing or invalid image digest for {name}: {digest!r}")
            digests.append((name, digest.removeprefix("sha256:")))
            reference = f"{image}@{digest}"
        references.append(f"{key}_REF={reference}\n")

    # Validate every digest before emitting any artifacts or environment entries.
    for name, digest in digests:
        directory = Path(os.environ["RUNNER_TEMP"]) / "digests" / name
        directory.mkdir(parents=True, exist_ok=True)
        (directory / digest).touch()
    with open(os.environ["GITHUB_ENV"], "a") as output:
        output.writelines(references)


if __name__ == "__main__":
    main()
