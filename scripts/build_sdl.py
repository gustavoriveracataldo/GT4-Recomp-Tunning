#!/usr/bin/env python3
"""Build the pinned 64-bit SDL3 G29 runtime without installing system libraries."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def positive_jobs(value):
    try:
        count = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("jobs must be a positive integer") from error
    if count < 1:
        raise argparse.ArgumentTypeError("jobs must be a positive integer")
    return count


def verify_inputs(root, source, pin, digest):
    if not (source / "CMakeLists.txt").is_file():
        raise RuntimeError("SDL sources are missing; run the source setup first")
    revision = subprocess.run(
        ["git", "-C", str(source), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    if revision != pin["revision"]:
        raise RuntimeError("SDL checkout does not match the locked revision")
    for patch in pin["patches"]:
        path = root / patch["path"]
        if not path.is_file() or digest(path) != patch["sha256"]:
            raise RuntimeError("SDL patch differs from the lock: " + patch["path"])
    for relative, expected in pin["final_sources"].items():
        path = source / relative
        if not path.is_file() or digest(path) != expected:
            raise RuntimeError("Prepared SDL driver differs from the lock: " + relative)


def validate_build(build):
    for relative in (
        "src/haptic/hidapi/SDL_hidapihaptic_lg4ff.c.o",
        "src/joystick/hidapi/SDL_hidapi_lg4ff.c.o",
    ):
        path = build / "CMakeFiles/SDL3-shared.dir" / relative
        if not path.is_file() or not path.stat().st_size:
            raise RuntimeError("Required G29 driver was not compiled: " + relative)
    configuration = build / "include-config-release/build_config/SDL_build_config.h"
    text = configuration.read_text()
    for macro in ("SDL_JOYSTICK_HIDAPI", "SDL_VIDEO_DRIVER_WAYLAND", "SDL_VIDEO_DRIVER_X11"):
        if not re.search(r"^#define\s+" + re.escape(macro) + r"\s+1\s*$", text, re.MULTILINE):
            raise RuntimeError("Required SDL backend was disabled: " + macro)
    library = build / "libSDL3.so.0"
    with library.open("rb") as stream:
        header = stream.read(20)
    if (header[:6] != b"\x7fELF\x02\x01" or len(header) != 20
            or int.from_bytes(header[18:20], "little") != 62):
        raise RuntimeError("SDL output must be a little-endian ELF64 x86-64 library")
    return library


def compiler_details(build):
    candidates = list((build / "CMakeFiles").glob("*/CMakeCCompiler.cmake"))
    if not candidates:
        raise RuntimeError("CMake did not record the SDL compiler identity")
    description = max(candidates, key=lambda path: path.stat().st_mtime_ns).read_text()
    result = {}
    for name, key in (("CMAKE_C_COMPILER", "path"), ("CMAKE_C_COMPILER_ID", "id"),
                      ("CMAKE_C_COMPILER_VERSION", "version")):
        match = re.search(r'set\(' + name + r' "([^"\n]+)"\)', description)
        if not match:
            raise RuntimeError("CMake compiler metadata is incomplete: " + name)
        result[key] = match[1]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-dir", type=Path, help="Private working directory (default: project .work)")
    parser.add_argument("--jobs", type=positive_jobs, default=4, help="Parallel build jobs (default: 4)")
    args = parser.parse_args()
    # Parsing first keeps --help independent of downloaded sources and the SDK.
    from common import ROOT, load_lock, sdk_run, sha256, verify_prepared_sources, work_root

    work = work_root(args.work_dir)
    lock = load_lock()
    verify_prepared_sources(work, ["sdl", "vulkan_headers"])
    pin = lock["sdl"]
    source = work / "sources/SDL-g29"
    build = work / "build/sdl"
    output = work / "runtime"
    verify_inputs(ROOT, source, pin, sha256)
    options = [
        "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_C_COMPILER=gcc", "-DCMAKE_CXX_COMPILER=g++",
        "-DCMAKE_C_FLAGS=-m64 -march=x86-64 -mtune=generic",
        "-DCMAKE_CXX_FLAGS=-m64 -march=x86-64 -mtune=generic", "-DCMAKE_SKIP_RPATH=ON",
        "-DSDL_SHARED=ON", "-DSDL_STATIC=OFF", "-DSDL_RPATH=OFF",
        "-DSDL_TEST_LIBRARY=OFF", "-DSDL_TESTS=OFF", "-DSDL_JOYSTICK=ON",
        "-DSDL_HAPTIC=ON", "-DSDL_HIDAPI=ON", "-DSDL_HIDAPI_JOYSTICK=ON",
        "-DSDL_VIDEO=ON", "-DSDL_WAYLAND=ON", "-DSDL_WAYLAND_SHARED=ON",
        "-DSDL_X11=ON", "-DSDL_X11_SHARED=ON",
    ]
    print("Configuring the private SDL3 G29 runtime in the pinned SDK", flush=True)
    sdk_run(work, ["cmake", "-S", str(source), "-B", str(build), "-G", "Ninja", *options], cwd=work)
    sdk_run(work, ["cmake", "--build", str(build), "--parallel", str(args.jobs)], cwd=work)
    verify_prepared_sources(work, ["sdl", "vulkan_headers"])
    verify_inputs(ROOT, source, pin, sha256)
    library = validate_build(build)
    compiler = compiler_details(build)
    output.mkdir(parents=True, exist_ok=True)
    # Replace the file atomically so an existing game retains its mapped library.
    descriptor, temporary_name = tempfile.mkstemp(prefix=".SDL3-", dir=output)
    os.close(descriptor)
    temporary = Path(temporary_name)
    try:
        shutil.copy2(library, temporary)
        temporary.replace(output / "libSDL3.so.0")
    finally:
        temporary.unlink(missing_ok=True)
    licenses = output / "licenses"
    licenses.mkdir(exist_ok=True)
    shutil.copy2(source / "LICENSE.txt", licenses / "SDL3.txt")
    artifact = output / "libSDL3.so.0"
    receipt = {
        "schema_version": 1, "built_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_url": pin["url"], "source_commit": pin["revision"],
        "source_files": pin["final_sources"], "patches": pin["patches"],
        "sdk_image": lock["sdk"]["image"], "compiler": compiler,
        "cmake_options": options, "architecture": "x86_64",
        "artifact": {"file": "libSDL3.so.0", "sha256": sha256(artifact), "size_bytes": artifact.stat().st_size},
        "license": {"file": "licenses/SDL3.txt", "sha256": sha256(licenses / "SDL3.txt")},
        "checks": {"G29_haptic_driver_compiled": True, "G29_joystick_driver_compiled": True,
                   "HIDAPI": True, "Wayland": True, "X11": True, "ELF64_x86_64": True},
    }
    (output / "provenance.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print("Private SDL3:", artifact, flush=True)
    print("SHA-256:", receipt["artifact"]["sha256"], flush=True)


if __name__ == "__main__":
    main()
