#!/usr/bin/env python3
"""Mirror coder/images' complete base directory and license without local edits."""

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
from urllib.request import Request, urlopen


REPOSITORY = "coder/images"
REF = "main"
LOCK_FILE = "upstream.lock.json"
ROOT = Path(__file__).resolve().parents[1]


def local_path(source):
    """Only upstream base files and its license may be written locally."""
    path = PurePosixPath(source)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"Unsafe upstream path: {source}")
    if source == "LICENSE.md":
        return source
    prefix = "images/base/"
    if source.startswith(prefix) and len(source) > len(prefix):
        return "base/" + source.removeprefix(prefix)
    raise ValueError(f"File is outside the upstream mirror: {source}")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def verify_local(root, lock):
    if lock["repository"] != REPOSITORY or lock["ref"] != REF:
        raise ValueError("Unexpected upstream repository or ref in lock file")
    if not re.fullmatch(r"[a-f0-9]{40}", lock["commit"]):
        raise ValueError("Invalid upstream commit in lock file")
    expected = set(lock["files"])
    if "LICENSE.md" not in expected or "base/ubuntu.Dockerfile" not in expected:
        raise ValueError("The upstream mirror must include the Dockerfile and license")
    for destination, entry in lock["files"].items():
        if destination != local_path(entry["source"]):
            raise ValueError(f"Invalid destination in lock file: {destination}")
        target = root / destination
        if any(parent.is_symlink() for parent in target.parents if parent != root.parent):
            raise ValueError(f"Symlink in mirror path: {destination}")
        if target.is_symlink() or not target.is_file():
            raise ValueError(f"Missing or nonregular mirrored file: {destination}")
        if sha256(target.read_bytes()) != entry["sha256"]:
            raise ValueError(f"Local edit in {destination}; keep customizations in node/")
        mode = entry.get("mode", "100644")
        if mode not in {"100644", "100755"}:
            raise ValueError(f"Unsupported file mode in {destination}: {mode}")
        if bool(target.stat().st_mode & 0o111) != (mode == "100755"):
            raise ValueError(f"Local executable mode change in {destination}")
    for path in (root / "base").rglob("*"):
        if path.is_symlink() or (path.is_file() and path.relative_to(root).as_posix() not in expected):
            raise ValueError(f"Untracked file in exact upstream mirror: {path.relative_to(root)}")


def fetch(url, api=False):
    headers = {"User-Agent": "rodriguezst-coder-images-upstream-sync"}
    if api:
        headers["Accept"] = "application/vnd.github+json"
        if token := os.environ.get("GH_TOKEN"):
            headers["Authorization"] = f"Bearer {token}"
    with urlopen(Request(url, headers=headers), timeout=60) as response:
        return response.read()


def upstream_snapshot():
    api = f"https://api.github.com/repos/{REPOSITORY}"
    commit = json.loads(fetch(f"{api}/commits/{REF}", api=True))["sha"]
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise ValueError("Upstream returned an invalid commit")
    tree = json.loads(fetch(f"{api}/git/trees/{commit}?recursive=1", api=True))
    if tree.get("truncated"):
        raise ValueError("Upstream tree was truncated; refusing an incomplete sync")
    files = {}
    for entry in tree["tree"]:
        source = entry["path"]
        if source != "LICENSE.md" and not source.startswith("images/base/"):
            continue
        if entry["type"] == "tree":
            continue
        if entry["type"] != "blob" or entry["mode"] not in {"100644", "100755"}:
            raise ValueError(f"Unsupported upstream file: {source}")
        data = fetch(f"https://raw.githubusercontent.com/{REPOSITORY}/{commit}/{source}")
        # Verify the downloaded bytes against the immutable Git tree, including
        # binary signing keys. Every file is downloaded before changing anything.
        blob = b"blob " + str(len(data)).encode() + b"\0" + data
        if hashlib.sha1(blob).hexdigest() != entry["sha"]:
            raise ValueError(f"Upstream blob hash mismatch: {source}")
        files[local_path(source)] = (source, data, entry["mode"])
    if "LICENSE.md" not in files or "base/ubuntu.Dockerfile" not in files:
        raise ValueError("Upstream snapshot is missing required files")
    return commit, files


def apply_snapshot(root, lock, commit, files):
    verify_local(root, lock)
    entries = {
        destination: {"source": source, "sha256": sha256(data), "mode": mode}
        for destination, (source, data, mode) in sorted(files.items())
    }
    # Changes elsewhere in coder/images should not create meaningless commits.
    previous = {
        path: {**entry, "mode": entry.get("mode", "100644")}
        for path, entry in lock["files"].items()
    }
    if previous == entries:
        return False
    for destination, entry in entries.items():
        if destination != local_path(entry["source"]):
            raise ValueError(f"Unsafe mirror destination: {destination}")
    for destination in sorted(set(lock["files"]) - set(entries)):
        (root / destination).unlink()
        print(f"Removed {destination}")
    for destination, (_, data, mode) in sorted(files.items()):
        target = root / destination
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        target.chmod(0o755 if mode == "100755" else 0o644)
        if previous.get(destination) != entries[destination]:
            print(f"Updated {destination}")
    new_lock = {"repository": REPOSITORY, "ref": REF, "commit": commit, "files": entries}
    (root / LOCK_FILE).write_text(json.dumps(new_lock, indent=2) + "\n")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the local mirror offline")
    args = parser.parse_args()
    lock = json.loads((ROOT / LOCK_FILE).read_text())
    verify_local(ROOT, lock)
    if args.check:
        print(f"Verified {len(lock['files'])} upstream files at {lock['commit']}")
        return
    commit, files = upstream_snapshot()
    changed = apply_snapshot(ROOT, lock, commit, files)
    print(f"Upstream {commit}: {'updated copied files' if changed else 'no mirrored file changes'}")
    if output := os.environ.get("GITHUB_OUTPUT"):
        with open(output, "a") as stream:
            stream.write(f"changed={str(changed).lower()}\n")
            stream.write(f"upstream_commit={commit}\n")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        print(f"Upstream sync failed: {error}", file=sys.stderr)
        sys.exit(1)
