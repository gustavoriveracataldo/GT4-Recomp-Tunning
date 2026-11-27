#!/usr/bin/env python3
"""Fetch pinned public sources and build tools without installing host packages."""
import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

from common import ROOT, load_lock, run, sha256, tree_inventory, verify_file, verify_tree, work_root, write_json


def git_output(directory, *arguments):
    return subprocess.check_output(["git", "-C", str(directory), *arguments]).strip()


def checkout(directory, specification):
    patches = specification.get("patches", [])
    for patch in patches:
        if sha256(ROOT / patch["path"]) != patch["sha256"]:
            raise ValueError("Changed published patch: " + patch["path"])
    receipt = directory / ".git/gt4-tuning-source.json"
    if directory.exists():
        if not receipt.is_file():
            raise ValueError(f"Unrecognized or incomplete source directory: {directory}; use a new --work-dir")
        recorded = json.loads(receipt.read_text())
        observed = git_output(directory, "diff", "--binary", "HEAD")
        import hashlib
        if (recorded["specification"] != specification
                or git_output(directory, "rev-parse", "HEAD").decode() != specification["revision"]
                or hashlib.sha256(observed).hexdigest() != recorded["diff_sha256"]):
            raise ValueError(f"Source identity or local changes differ: {directory}")
        print("Verified existing source:", directory, flush=True)
        return
    directory.parent.mkdir(parents=True, exist_ok=True)
    run(["git", "init", directory])
    run(["git", "-C", directory, "config", "core.autocrlf", "true" if specification.get("autocrlf") else "false"])
    run(["git", "-C", directory, "remote", "add", "origin", specification["url"]])
    run(["git", "-C", directory, "fetch", "--depth", "1", "origin", specification["revision"]])
    run(["git", "-C", directory, "checkout", "--detach", "FETCH_HEAD"])
    if git_output(directory, "rev-parse", "HEAD").decode() != specification["revision"]:
        raise ValueError("Fetched revision differs from source lock")
    for patch in patches:
        run(["git", "-C", directory, "apply", "--index", "--check", ROOT / patch["path"]])
        run(["git", "-C", directory, "apply", "--index", ROOT / patch["path"]])
    for relative, expected in specification.get("final_sources", {}).items():
        if sha256(directory / relative) != expected:
            raise ValueError("Patched source differs from reviewed identity: " + relative)
    import hashlib
    write_json(receipt, {"specification": specification,
                         "diff_sha256": hashlib.sha256(git_output(directory, "diff", "--binary", "HEAD")).hexdigest()})


def reference_image(work, specification):
    downloads = work / "downloads"
    downloads.mkdir(parents=True, exist_ok=True)
    image = downloads / specification["filename"]
    if not image.exists():
        temporary = image.with_name(image.name + ".part")
        run(["curl", "--fail", "--location", "--retry", "3", "--connect-timeout", "30", "--max-time", "600",
             "--output", temporary, specification["url"]])
        verify_file(temporary, specification)
        temporary.replace(image)
    verify_file(image, specification)
    reference = work / "reference"
    appdir = reference / "squashfs-root"
    receipt = reference / "extracted.json"
    if appdir.exists():
        recorded = json.loads(receipt.read_text()) if receipt.is_file() else {}
        if recorded.get("AppImage_sha256") != specification["sha256"] or "inventory" not in recorded:
            raise ValueError("Unrecognized AppImage extraction; use a new --work-dir")
        verify_tree(appdir, recorded["inventory"])
        return
    reference.mkdir(parents=True, exist_ok=True)
    image.chmod(image.stat().st_mode | 0o100)
    run([image, "--appimage-extract"], cwd=reference)
    for relative in ["usr/bin/GT4Recomp", "usr/bin/game/shaders/raster.spv"]:
        if not (appdir / relative).is_file():
            raise ValueError("Reference AppImage does not have the expected layout: " + relative)
    write_json(receipt, {"AppImage_sha256": specification["sha256"],
                         "launcher_sha256": sha256(appdir / "usr/bin/GT4Recomp"), "inventory": tree_inventory(appdir)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-dir", type=Path)
    args = parser.parse_args()
    if platform.system() != "Linux" or platform.machine().lower() not in {"x86_64", "amd64"}:
        parser.error("This recipe targets Linux x86-64")
    for command in ["git", "curl", "podman"]:
        if not shutil.which(command):
            parser.error(f"Missing {command}; install it using your distribution's documented method")
    work = work_root(args.work_dir)
    if work == ROOT:
        parser.error("The work directory must be separate from the repository root")
    work.mkdir(parents=True, exist_ok=True)
    lock = load_lock()
    gt4 = work / "sources/gt4"
    for directory, name in [(gt4, "gt4"), (gt4 / "private/references/ps2-web-recomp", "donor"),
                            (work / "sources/Vulkan-Headers", "vulkan_headers"), (work / "sources/SDL-g29", "sdl")]:
        checkout(directory, lock[name])
    environment = gt4 / "private/tooling-venv"
    python = environment / "bin/python"
    if not python.is_file():
        run([sys.executable, "-m", "venv", environment])
    run([python, "-m", "pip", "install", "-r", gt4 / "scripts/requirements.txt"])
    if subprocess.run(["podman", "image", "exists", lock["sdk"]["image"]]).returncode:
        run(["podman", "pull", lock["sdk"]["image"]])
    reference_image(work, lock["reference"])
    print("Public sources and private build workspace prepared:", work, flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"setup: {error}", file=sys.stderr)
        raise SystemExit(1)
