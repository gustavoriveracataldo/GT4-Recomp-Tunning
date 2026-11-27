#!/usr/bin/env python3
"""Prepare a private native launcher from the rebuilt game and corrected SDL."""
import argparse
import ctypes
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

from common import active_programs, load_lock, sha256, tree_inventory, verify_file, verify_tree, work_root, write_json


def g29_settings(library):
    class Guid(ctypes.Structure):
        _fields_ = [("data", ctypes.c_ubyte * 16)]

    sdl = ctypes.CDLL(str(library))
    sdl.SDL_Init.argtypes = [ctypes.c_uint32]
    sdl.SDL_Init.restype = ctypes.c_bool
    sdl.SDL_GetJoysticks.argtypes = [ctypes.POINTER(ctypes.c_int)]
    sdl.SDL_GetJoysticks.restype = ctypes.POINTER(ctypes.c_uint32)
    for name in ["SDL_GetJoystickVendorForID", "SDL_GetJoystickProductForID"]:
        function = getattr(sdl, name)
        function.argtypes = [ctypes.c_uint32]
        function.restype = ctypes.c_uint16
    sdl.SDL_GetJoystickGUIDForID.argtypes = [ctypes.c_uint32]
    sdl.SDL_GetJoystickGUIDForID.restype = Guid
    sdl.SDL_free.argtypes = [ctypes.c_void_p]
    sdl.SDL_Quit.argtypes = []
    if not sdl.SDL_Init(0x200):
        raise ValueError("SDL could not enumerate joysticks")
    count = ctypes.c_int()
    devices = sdl.SDL_GetJoysticks(ctypes.byref(count))
    try:
        matches = [devices[i] for i in range(count.value)
                   if (sdl.SDL_GetJoystickVendorForID(devices[i]), sdl.SDL_GetJoystickProductForID(devices[i])) == (0x046d, 0xc24f)]
        if len(matches) != 1:
            raise ValueError("Connect exactly one G29 in PS3 mode for --g29, or omit --g29 and use the Wheel page")
        guid = bytes(sdl.SDL_GetJoystickGUIDForID(matches[0]).data).hex()
    finally:
        sdl.SDL_free(devices)
        sdl.SDL_Quit()
    text = ('[wheel]\nversion = 1\nenabled = true\nmode = "dfp"\n'
            f'device_guid = "{guid}"\ndevice_name = "Logitech G29"\npreset = "logitech_ps"\n\n'
            '[steering]\nsource = "axis:0"\nrotation_degrees = 900\ninvert = false\n')
    for name, axis in [("throttle", 2), ("brake", 3), ("clutch", 1)]:
        text += (f'\n[{name}]\nsource = "axis:{axis}"\nmode = "inverted"\ndeadzone = 0.02\n'
                 'saturation = 0.98\ncurve = "linear"\n')
    text += '\n[ffb]\nenabled = true\nstrength = 1.0\ndamper = 0.0\ninvert = false\ncentering_spring = "off"\n'
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-dir", type=Path)
    parser.add_argument("--variant", choices=["fixed", "baseline"], default="fixed")
    parser.add_argument("--g29", action="store_true", help="Create native Linux G29 mapping in a new profile")
    parser.add_argument("--import-card", type=Path, help="Copy your own raw PS2 card into a new profile; never overwrite")
    args = parser.parse_args()
    if active_programs():
        parser.error("Close GT4Recomp game and launcher normally before packaging")
    work = work_root(args.work_dir)
    lock = load_lock()
    profile = work / "profiles" / args.variant
    if args.import_card and profile.exists():
        raise ValueError("--import-card only accepts a new profile; use the launcher's Saves import for an existing profile")
    build = json.loads((work / "artifacts" / args.variant / "build-receipt.json").read_text())
    runtime = json.loads((work / "runtime/provenance.json").read_text())
    reference = work / "reference/squashfs-root"
    reference_receipt = json.loads((work / "reference/extracted.json").read_text())
    if reference_receipt["AppImage_sha256"] != lock["reference"]["sha256"]:
        raise ValueError("Reference AppImage identity changed")
    verify_tree(reference, reference_receipt["inventory"])
    for key in ["binary", "core", "elf"]:
        verify_file(Path(build[key]["path"]), build[key])
    library = work / "runtime/libSDL3.so.0"
    verify_file(library, runtime["artifact"])
    wheel_path = profile / "data-home/GT4Recomp/user/wheel.toml"
    wheel_text = None
    if args.g29:
        if wheel_path.exists():
            raise ValueError("Existing wheel settings are preserved; configure them through the launcher's Wheel page")
        wheel_text = g29_settings(library)
    imported_card = None
    if args.import_card:
        imported_card = args.import_card.expanduser().resolve(strict=True)
        if not imported_card.is_file() or imported_card.stat().st_size not in [8388608, 8650752]:
            raise ValueError("Expected your own 8 MiB raw PS2 card, with or without spare/ECC bytes")
    iso = Path(build["iso"]["path"])
    if (iso.stat().st_size, iso.stat().st_mtime_ns) != (build["iso"]["size_bytes"], build["iso"]["mtime_ns"]):
        raise ValueError("ISO changed since the verified build")
    appdir = work / "launchers" / (args.variant + ".AppDir")
    manifest_path = work / "installations" / (args.variant + ".json")
    if appdir.exists():
        if not manifest_path.is_file():
            raise ValueError("Unrecognized launcher directory; use a new --work-dir")
        old = json.loads(manifest_path.read_text())
        if old["binary_sha256"] != build["binary"]["sha256"] or old["SDL3_sha256"] != runtime["artifact"]["sha256"]:
            raise ValueError("An existing launcher has different binaries; use a new --work-dir")
        verify_tree(appdir, old["inventory"])
    else:
        appdir.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(reference, appdir, symlinks=True)
        for source, relative in [(Path(build["binary"]["path"]), "usr/bin/game/gt4"),
                                 (library, "usr/bin/game/lib/libSDL3.so.0")]:
            destination = appdir / relative
            destination.unlink()
            shutil.copy2(source, destination)
    home = profile / "data-home/GT4Recomp"
    prepared = home / "data/games/gt4/prepared"
    prepared.mkdir(parents=True, exist_ok=True)
    for key, filename in [("core", "CORE.GT4"), ("elf", "SCUS_973.28")]:
        destination = prepared / filename
        if destination.exists():
            verify_file(destination, build[key])
        else:
            shutil.copy2(build[key]["path"], destination)
    pins = json.loads((Path(build["source_dir"]) / "docs/inputs/usa-v2.00.json").read_text())
    image = build["iso"]
    receipt = {"schema_version": 3, "launcher_version": "1.3.0-rc15", "payload": "bundled", "game": "gt4",
               "disc": {"path": str(iso), "size_bytes": image["size_bytes"], "sha256": image["sha256"],
                        "serial": "SCUS-97328", "version": "2.00", "volume_identifier": ""},
               "image": {"file": iso.name, "linked_path": str(iso), "size_bytes": image["size_bytes"],
                         "modified_unix_nanos": image["mtime_ns"], "sha256": image["sha256"]},
               "qualified_dump": image["sha256"] == pins["disc"]["sha256"] and image["size_bytes"] == pins["disc"]["size_bytes"],
               "core": {k: build["core"][k] for k in ["size_bytes", "sha256"]},
               "elf": {k: build["elf"][k] for k in ["size_bytes", "sha256"]}, "prepared_unix_seconds": int(time.time())}
    write_json(prepared / "prepare.json", receipt)
    settings = home / "user/config/settings.toml"
    if not settings.exists():
        settings.parent.mkdir(parents=True, exist_ok=True)
        settings.write_text('schema_version = 9\n\n[settings]\nrenderer = "coregs20"\nrender_scale = "100"\n'
                            'fullscreen = "on"\nframe_rate = "60"\nvsync = "off"\nperformance_report = "on"\n'
                            'discord_rich_presence = "off"\n\n[game]\nselected = "gt4"\n\n[install]\n'
                            'disc_path = ' + json.dumps(str(iso), ensure_ascii=False) + '\n')
    if args.import_card:
        destination = home / "data/games/gt4/runtime/card.ps2"
        if destination.exists():
            raise ValueError("Existing memory card is preserved; import through the launcher's Saves page")
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(imported_card, destination)
    if wheel_text is not None:
        wheel_path.parent.mkdir(parents=True, exist_ok=True)
        wheel_path.write_text(wheel_text)
    manifest = {"schema_version": 1, "variant": args.variant, "appdir": str(appdir), "profile": str(profile),
                "binary_sha256": build["binary"]["sha256"], "SDL3_sha256": runtime["artifact"]["sha256"],
                "iso": image, "prepared": str(prepared), "inventory": tree_inventory(appdir),
                "scope": "GT4 NTSC-U v2.00 only; reference Spec II executable is not rebuilt or qualified"}
    write_json(manifest_path, manifest)
    print("Private launcher prepared:", appdir)
    print("Persistent isolated profile:", profile)
    print("No game binary or user data should be committed or uploaded.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        print(f"package: {error}", file=sys.stderr)
        raise SystemExit(1)
