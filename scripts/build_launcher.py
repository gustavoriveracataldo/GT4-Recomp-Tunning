#!/usr/bin/env python3
"""Maintainer build of the generic native launcher; no game data required."""
import argparse
import json
import os
from pathlib import Path
import subprocess

from common import ROOT, run, sha256, verify_prepared_sources, work_root, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-dir", type=Path)
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    work = work_root(args.work_dir)
    verify_prepared_sources(work, ["gt4"])
    image = "localhost/gt4-tunning-launcher:rust-1.92"
    if subprocess.run(["podman", "image", "exists", image]).returncode:
        run(["podman", "build", "--tag", image, "--file", ROOT / "installer/launcher.Containerfile", ROOT])
    source = work / "sources/gt4"
    cargo, target = work / "maintainer/cargo", work / "maintainer/target"
    cargo.mkdir(parents=True, exist_ok=True)
    target.mkdir(parents=True, exist_ok=True)
    command = ["podman", "run", "--rm", "--userns=keep-id", "--security-opt=label=disable",
               "--volume", f"{source}:/src:rw", "--volume", f"{cargo}:/cargo:rw", "--volume", f"{target}:/target:rw",
               "--env", "CARGO_HOME=/cargo", "--env", "CARGO_TARGET_DIR=/target",
               "--env", "RUSTFLAGS=--remap-path-prefix=/src=gt4recomp-source --remap-path-prefix=/cargo=cargo-source",
               "--workdir", "/src/launcher", image, "cargo", "build", "--locked", "--release", "-p", "gt4l-tauri",
               "--features", "appimage,tauri/custom-protocol", "--jobs", str(args.jobs)]
    run(command)
    verify_prepared_sources(work, ["gt4"])
    binary = target / "release/GT4Recomp"
    write_json(work / "maintainer/launcher-receipt.json", {"schema_version": 1, "source": source.as_posix(),
               "source_lock_sha256": sha256(ROOT / "sources.lock.json"), "toolchain": image,
               "binary": {"path": str(binary), "sha256": sha256(binary), "size_bytes": binary.stat().st_size},
               "scope": "generic native launcher, with no game program or game data"})
    print("Generic launcher:", binary)


if __name__ == "__main__":
    main()
