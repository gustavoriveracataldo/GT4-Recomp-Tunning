#!/usr/bin/env python3
"""Build the native launcher AppImage with ISO preparation integrated."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

from common import ROOT, run, sha256, tree_inventory, write_json


def recipe_files():
    files = [ROOT / name for name in ["VERSION", "README.md", "LICENSE", "THIRD_PARTY.md", "sources.lock.json", "ejecutar.sh", "installer/AppRun", "installer/gt4-tunning-installer.desktop"]]
    for directory, pattern in [("scripts", "*.py"), ("patches", "*.patch"), ("LICENSES", "*.txt"),
                               ("docs", "*.md"), ("assets", "*.svg"), ("installer", "*.json")]:
        files.extend((ROOT / directory).rglob(pattern))
    result = sorted(set(files))
    for path in result:
        if path.is_symlink() or not path.is_file() or b"\0" in path.read_bytes():
            raise ValueError("Installer recipe may contain only regular source files: " + str(path))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--launcher", type=Path, required=True, help="Rebuilt generic native launcher; never the game executable")
    args = parser.parse_args()
    launcher_bytes = args.launcher.read_bytes()
    if args.launcher.name != "GT4Recomp" or not launcher_bytes.startswith(b"\x7fELF\x02\x01") or b"GT4_TUNING_BUILDER" not in launcher_bytes:
        raise ValueError("Expected the generic integrated native launcher, never a compiled game executable")
    for command in ["curl", "mksquashfs"]:
        if not shutil.which(command):
            parser.error("Maintainer build tool missing: " + command)
    version = (ROOT / "VERSION").read_text().strip()
    if not version or any(c not in "0123456789.-abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ" for c in version):
        raise ValueError("Unsupported release version")
    if version.encode() not in launcher_bytes:
        raise ValueError("Launcher build does not contain the VERSION identity; rebuild the Tuning launcher first")
    build = ROOT / ".work/launcher-release-build"
    build.mkdir(parents=True, exist_ok=True)
    runtime_pin = json.loads((ROOT / "installer/runtime.lock.json").read_text())["runtime"]
    runtime = build / "runtime-x86_64"
    if not runtime.exists():
        partial = runtime.with_suffix(".part")
        run(["curl", "--fail", "--location", "--retry", "3", "--max-time", "180", "--output", partial, runtime_pin["url"]])
        if sha256(partial) != runtime_pin["sha256"]:
            raise ValueError("AppImage runtime download differs from the source lock")
        partial.replace(runtime)
    if sha256(runtime) != runtime_pin["sha256"]:
        raise ValueError("Cached AppImage runtime differs from the source lock")
    if sha256(ROOT / runtime_pin["license"]) != runtime_pin["license_sha256"]:
        raise ValueError("AppImage runtime license differs from its recorded source")
    appdir = build / ("GT4-Recomp-Tunning-" + version + ".AppDir")
    if appdir.exists():
        shutil.rmtree(appdir)
    appdir.mkdir()
    inventory = {}
    for source in recipe_files():
        relative = source.relative_to(ROOT)
        destination = appdir / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        inventory[relative.as_posix()] = {"sha256": sha256(destination), "size_bytes": destination.stat().st_size}
    for required in ["scripts/launcher_bootstrap.py", "scripts/launcher_build.py"]:
        if required not in inventory:
            raise ValueError("Launcher component missing: " + required)
    # Exercise the actual packaged parser with the native launcher's arguments.
    # Preflight does not extract data or build anything and may report missing
    # host tools on a packaging machine; an unsupported interface is an error.
    contract = subprocess.run([sys.executable, appdir / "scripts/launcher_build.py",
                               "--iso", appdir / "README.md", "--data-root", appdir,
                               "--cancel-on-eof", "--preflight"], capture_output=True, text=True)
    try:
        preflight = json.loads(contract.stdout)
    except ValueError as error:
        raise ValueError("Packaged helper does not accept the native launcher interface: " + contract.stderr) from error
    if contract.returncode not in [0, 1] or not {"ok", "errors", "warnings"}.issubset(preflight):
        raise ValueError("Packaged helper returned an unsupported preflight response")
    executable = appdir / "usr/bin/GT4Recomp"
    executable.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(args.launcher, executable)
    executable.chmod(0o755)
    inventory["usr/bin/GT4Recomp"] = {"sha256": sha256(executable), "size_bytes": executable.stat().st_size}
    write_json(appdir / "release-files.json", {"schema_version": 1, "version": version, "files": inventory})
    shutil.copy2(ROOT / "installer/AppRun", appdir / "AppRun")
    (appdir / "AppRun").chmod(0o755)
    shutil.copy2(ROOT / "installer/gt4-tunning-installer.desktop", appdir / "gt4-tunning-installer.desktop")
    shutil.copy2(ROOT / "assets/icon.svg", appdir / "gt4-tunning-installer.svg")
    (appdir / ".DirIcon").symlink_to("gt4-tunning-installer.svg")
    args.output.mkdir(parents=True, exist_ok=True)
    name = f"GT4-Recomp-Tunning-{version}-x86_64"
    squashfs = build / (name + ".squashfs")
    squashfs.unlink(missing_ok=True)
    run(["mksquashfs", appdir, squashfs, "-noappend", "-all-root", "-no-xattrs", "-comp", "zstd",
         "-processors", "2", "-mkfs-time", "0", "-all-time", "0"])
    image = args.output / (name + ".AppImage")
    image_pending = image.with_name(image.name + ".pending")
    with image_pending.open("wb") as output:
        for source in [runtime, squashfs]:
            with source.open("rb") as stream:
                shutil.copyfileobj(stream, output)
    image_pending.chmod(0o755)
    image_pending.replace(image)
    archive = args.output / (name + ".tar.gz")
    with tarfile.open(archive, "w:gz") as output:
        output.add(appdir, arcname="GT4-Recomp-Tunning", recursive=True)
    (args.output / "SHA256SUMS").write_text("".join(f"{sha256(path)}  {path.name}\n" for path in [image, archive]))
    write_json(build / "packaging-receipt.json", {"version": version, "runtime": runtime_pin,
               "recipe_files": len(inventory), "appdir_inventory": tree_inventory(appdir),
               "assets": {p.name: {"sha256": sha256(p), "size_bytes": p.stat().st_size} for p in [image, archive]},
               "scope": "Native generic launcher and source recipe only; no game, ISO, generated game code or saves"})
    print("Launcher AppImage:", image)
    print("Archive fallback:", archive)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"launcher package: {error}", file=sys.stderr)
        raise SystemExit(1)
