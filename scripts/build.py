#!/usr/bin/env python3
"""Recompile GT4 v2.00 from the user's ISO using the pinned Linux sources."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


INPUT_FOLDERS = (
    "vu1-image", "vu1-gen", "vu0-image", "vu0-gen", "frame-cost-runtime",
    "port-hw", "frameskip-guard-runtime", "usb-runtime", "memcard-runtime",
    "spu2-runtime", "ipu-fast-runtime", "aspect", "release-units",
)

# pycdlib is installed in the prepared host venv, not necessarily in the Python
# running this entry point. Extract only the pinned CORE, never the whole disc.
EXTRACT_CORE = r"""
import hashlib, json, pathlib, sys
import pycdlib
image, output = map(pathlib.Path, sys.argv[1:3])
expected = json.loads(sys.argv[3])
disc = pycdlib.PyCdlib()
disc.open(str(image))
try:
    with disc.open_file_from_iso(iso_path='/CORE.GT4;1') as source:
        data = source.read(expected['size_bytes'] + 1)
finally:
    disc.close()
actual = {'size_bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
if actual != expected:
    raise SystemExit('The ISO CORE.GT4 does not match the supported USA v2.00 pin')
if output.is_symlink():
    raise SystemExit('Refusing a symbolic link as the CORE output')
if output.exists():
    if not output.is_file() or output.read_bytes() != data:
        raise SystemExit('Existing CORE differs; choose a fresh --work-dir')
else:
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('xb') as destination:
        destination.write(data)
"""

VERIFY_DONOR = r"""
import pathlib, sys
root = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(root / 'scripts'))
from ee_producer import trusted_manifests, verify_donor
manifest = trusted_manifests()['external-recomp-references.json']
reference = next(item for item in manifest['references'] if item['name'] == 'ps2-web-recomp')
verify_donor(root, reference)
"""


def positive_jobs(value):
    count = int(value)
    if count < 1:
        raise argparse.ArgumentTypeError("--jobs must be at least 1")
    return count


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def file_identity(path, digest):
    if path.is_symlink() or not path.is_file():
        raise RuntimeError(f"Expected a regular generated file: {path}")
    return {"path": str(path.resolve()), "size_bytes": path.stat().st_size, "sha256": digest(path)}


def inventory(paths, checkout, digest):
    result = {}
    for output in paths:
        if output.is_symlink() or not output.exists():
            raise RuntimeError(f"Missing or linked generated output: {output}")
        entries = sorted(output.rglob("*")) if output.is_dir() else [output]
        for path in entries:
            if path.is_symlink():
                raise RuntimeError(f"Linked generated output is unsupported: {path}")
            if path.is_file():
                result[str(path.relative_to(checkout))] = file_identity(path, digest)["sha256"]
    if not result:
        raise RuntimeError("The generation stage produced no files")
    return result


def generation_stage(name, outputs, inputs, action, work, checkout, digest):
    """Reuse only recorded, byte-verified complete outputs; never delete partial work."""
    receipt = work / "receipts" / f"build-{name}.json"
    if receipt.exists():
        recorded = json.loads(receipt.read_text(encoding="utf-8"))
        if recorded.get("inputs") != inputs or recorded.get("files") != inventory(outputs, checkout, digest):
            raise RuntimeError(f"Stage {name} differs from its receipt; choose a fresh --work-dir")
        print(f"Verified existing generation stage: {name}", flush=True)
        return
    occupied = [str(path) for path in outputs if path.exists() or path.is_symlink()]
    if occupied:
        raise RuntimeError(f"Unrecorded or partial {name} outputs: {', '.join(occupied)}. Choose a fresh --work-dir; nothing was removed")
    action()
    write_json(receipt, {"inputs": inputs, "files": inventory(outputs, checkout, digest)})


def build(args):
    # Keep --help usable before setup.py has prepared sources or dependencies.
    from common import load_lock, run, sdk_run, sha256, verify_prepared_sources, work_root

    work = work_root(args.work_dir)
    checkout = work / "sources/gt4"
    private = checkout / "private"
    python = private / "tooling-venv/bin/python"
    donor = private / "references/ps2-web-recomp"
    if not python.is_file() or not (checkout / "scripts/linux/v200-inputs.sh").is_file():
        raise RuntimeError("Sources or Python venv are missing; run scripts/setup.py with the same --work-dir first")
    iso = args.iso.expanduser().resolve(strict=True)
    if not iso.is_file():
        raise RuntimeError("--iso must point to a regular ISO file")
    lock = load_lock()
    verify_prepared_sources(work, ["gt4", "vulkan_headers"])
    lock_hash = hashlib.sha256(json.dumps(lock, sort_keys=True).encode()).hexdigest()
    source_inputs = {"lock_sha256": lock_hash}
    run([str(python), "-I", "-c", VERIFY_DONOR, str(checkout)], cwd=checkout)

    metadata = iso.stat()
    iso_record = {"path": str(iso), "sha256": sha256(iso), "size_bytes": metadata.st_size,
                  "mtime_ns": metadata.st_mtime_ns}
    pin = json.loads((checkout / "docs/inputs/usa-v2.00.json").read_text())["files"]["/CORE.GT4;1"]
    core_input = private / "tuning-input/CORE.GT4"
    run([str(python), "-I", "-c", EXTRACT_CORE, str(iso), str(core_input), json.dumps(pin)], cwd=checkout)
    after = iso.stat()
    if (after.st_size, after.st_mtime_ns) != (metadata.st_size, metadata.st_mtime_ns):
        raise RuntimeError("The ISO changed during verification; retry with an unchanged image")

    producer = private / "tuning-ee-producer"
    producer_files = [producer / name for name in ("CORE.GT4", "SCUS_973.28.elf", "producer.json")]
    generation_stage("producer", producer_files, {**source_inputs, "core": pin},
                     lambda: run([str(python), "scripts/ee_producer.py", "prepare", "--assets-root", str(checkout),
                                  "--output", str(producer), "--core", str(core_input)], cwd=checkout),
                     work, checkout, sha256)
    tool_build = producer / "tool-build"
    sdk_run(work, ["cmake", "-S", "tools/ee_producer", "-B", str(tool_build), "-G", "Ninja",
                   "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_CXX_COMPILER=clang++", f"-DGT4_DONOR={donor}"], cwd=checkout)
    sdk_run(work, ["cmake", "--build", str(tool_build), "--target", "eerecomp", "--parallel", str(args.jobs)], cwd=checkout)
    vu_build = private / "tuning-tools-build"
    sdk_run(work, ["cmake", "-S", ".", "-B", str(vu_build), "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release",
                   "-DCMAKE_CXX_COMPILER=clang++", f"-DGT4_DONOR={donor}"], cwd=checkout)
    sdk_run(work, ["cmake", "--build", str(vu_build), "--target", "gt4_vu_recomp", "--parallel", str(args.jobs)], cwd=checkout)
    translator = tool_build / "eerecomp"
    vu_tool = vu_build / "gt4_vu_recomp"
    environment = os.environ.copy()
    environment["GT4_LINUX_VU_RECOMP"] = str(vu_tool)
    generated = [private / f"tuning-{name}" for name in INPUT_FOLDERS]
    generated.append(private / "tuning-release-units.camera360-units.json")
    generation_stage("v200-inputs", generated,
                     {**source_inputs, "core": pin, "translator_sha256": sha256(translator), "vu_tool_sha256": sha256(vu_tool)},
                     lambda: run(["bash", "scripts/linux/v200-inputs.sh", "tuning"], cwd=checkout, env=environment),
                     work, checkout, sha256)

    direct_gears = private / "tuning-hshifter-units"
    direct_gears_receipt = direct_gears.with_name(direct_gears.name + ".hshifter.json")
    generation_stage("direct-gears", [direct_gears, direct_gears_receipt], source_inputs,
                     lambda: run([str(python), "scripts/hshifter_units.py", "prepare",
                                  str(private / "tuning-release-units"), str(direct_gears)], cwd=checkout),
                     work, checkout, sha256)

    shader_dir = private / "tuning-shaders"
    reference = work / "reference/squashfs-root/usr/bin/game/shaders"
    shader_pins = {Path(item["path"]).name: {key: item[key] for key in ("size_bytes", "sha256")}
                   for item in json.loads((checkout / "docs/inputs/slice114-native-base.json").read_text())["runtime_dependencies"]
                   if "/shaders/" in item["path"] and item["path"].endswith(".spv")}
    if len(shader_pins) != 9:
        raise RuntimeError("Expected exactly nine pinned public reference shaders")

    def copy_shaders():
        for name, expected in shader_pins.items():
            actual = file_identity(reference / name, sha256)
            if any(actual[key] != expected[key] for key in expected):
                raise RuntimeError(f"The verified public reference shader differs from its pin: {name}")
        shader_dir.mkdir()
        for name in shader_pins:
            shutil.copy2(reference / name, shader_dir / name)

    generation_stage("shaders", [shader_dir], {**source_inputs, "shader_pins": shader_pins}, copy_shaders,
                     work, checkout, sha256)
    alarm = private / "tuning-iop-alarm"
    generation_stage("iop-alarm", [alarm], source_inputs,
                     lambda: run([str(python), "scripts/prepare_iop_alarm.py", str(alarm)], cwd=checkout),
                     work, checkout, sha256)

    build_dir = private / f"tuning-{args.variant}-game-build"
    options = {
        "GT4_PYTHON": "/usr/bin/python3", "GT4_DONOR": str(donor),
        "GT4_LINUX_PORT_DIR": str(private / "tuning-port-hw"), "GT4_LINUX_SHADER_DIR": str(shader_dir),
        "GT4_LINUX_RUNTIME_CAPSULE": str(private / "tuning-frame-cost-runtime"),
        "GT4_LINUX_VU1_GENERATED_DIR": str(private / "tuning-vu1-gen"),
        "GT4_LINUX_VU0_GENERATED_DIR": str(private / "tuning-vu0-gen"),
        "GT4_LINUX_VU0_IMAGE": str(private / "tuning-vu0-image/vu0_image.bin"),
        "GT4_LINUX_LICENSE_GUARD": str(private / "tuning-frameskip-guard-runtime"),
        "GT4_LINUX_USB_RUNTIME": str(private / "tuning-usb-runtime"),
        "GT4_LINUX_MEMCARD_RUNTIME": str(private / "tuning-memcard-runtime"),
        "GT4_LINUX_IPU_RUNTIME": str(private / "tuning-ipu-fast-runtime"),
        "GT4_LINUX_SPU2_RUNTIME": str(private / "tuning-spu2-runtime"),
        "GT4_LINUX_GAME_UNITS": str(private / "tuning-release-units"), "GT4_LINUX_HW_GS": "ON",
        "GT4_LINUX_HSHIFTER_UNITS": str(direct_gears),
        "GT4_IOP_ALARM_RUNTIME_SOURCE": str(alarm) if args.variant == "fixed" else "",
    }
    command = ["cmake", "-S", ".", "-B", str(build_dir), "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release",
               "-DCMAKE_CXX_COMPILER=clang++", "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON",
               "-DCMAKE_CXX_FLAGS=-I/opt/gt4-vulkan-headers/include"]
    command.extend(f"-D{key}={value}" for key, value in options.items())
    sdk_run(work, command, cwd=checkout)
    commands = json.loads((build_dir / "compile_commands.json").read_text())
    original_alarm = donor / "runtime/src/iop/libs.cpp"
    selected_alarm = alarm / "libs.cpp" if args.variant == "fixed" else original_alarm
    rejected_alarm = original_alarm if args.variant == "fixed" else alarm / "libs.cpp"
    selected_count = sum(Path(item["file"]).resolve() == selected_alarm.resolve() for item in commands)
    rejected_count = sum(Path(item["file"]).resolve() == rejected_alarm.resolve() for item in commands)
    if selected_count != 1 or rejected_count:
        raise RuntimeError("The CMake graph did not select exactly the intended IOP alarm source")
    direct_sources = sum(Path(item["file"]).resolve() == (checkout / "native/hshifter.cpp").resolve() for item in commands)
    hook_windows = [item for item in commands if Path(item["file"]).resolve() == (checkout / "native/linux/sdl_window.cpp").resolve()]
    if direct_sources != 1 or not hook_windows or not all("GT4_HSHIFTER_HOOKS" in item.get("command", " ".join(item.get("arguments", []))) for item in hook_windows):
        raise RuntimeError("The CMake graph lacks the direct-gear controller or its activation contract")
    for name in ("unit_0094.cpp", "unit_009A.cpp", "unit_00A2.cpp"):
        if sum(Path(item["file"]).resolve() == (direct_gears / name).resolve() for item in commands) != 1:
            raise RuntimeError("The CMake graph did not select the verified direct-gear units")
    sdk_run(work, ["cmake", "--build", str(build_dir), "--target", "gt4_linux_window", "--parallel", str(args.jobs)], cwd=checkout)
    verify_prepared_sources(work, ["gt4", "vulkan_headers"])

    artifact_dir = work / "artifacts" / args.variant
    artifact_dir.mkdir(parents=True, exist_ok=True)
    binary = artifact_dir / "gt4_linux_window"
    compiled = build_dir / "gt4_linux_window"
    if binary.is_symlink():
        raise RuntimeError("Refusing a symbolic link as the game artifact")
    if binary.exists() and sha256(binary) != sha256(compiled):
        raise RuntimeError("An earlier different game artifact exists; choose a fresh --work-dir instead of overwriting it")
    if not binary.exists():
        shutil.copy2(compiled, binary)
    identity = file_identity(binary, sha256)
    (artifact_dir / "SHA256SUMS").write_text(f"{identity['sha256']}  gt4_linux_window\n", encoding="utf-8")
    head = subprocess.check_output(["git", "-C", str(checkout), "rev-parse", "HEAD"], text=True).strip()
    receipt = {"schema_version": 1, "variant": args.variant, "created_utc": datetime.now(timezone.utc).isoformat(),
               "features": ["direct-h-shifter-v1", "direct-h-shifter-replay-v1", "manual-clutch-v1", "manual-clutch-replay-v3", "manual-clutch-awd-v1", "manual-clutch-replay-v4", "manual-clutch-center-v1", "manual-clutch-replay-v5", "manual-clutch-transfer-v1", "manual-clutch-replay-v6"],
               "source_dir": str(checkout), "build_dir": str(build_dir), "binary": identity, "iso": iso_record,
               "core": file_identity(producer / "CORE.GT4", sha256), "elf": file_identity(producer / "SCUS_973.28.elf", sha256),
               "shaders": {"directory": str(shader_dir), "files": shader_pins}, "build_options": options,
               "source": {"head": head, "locked_source": lock["gt4"], "lock_sha256": lock_hash}, "sdk": lock["sdk"],
               "iop_runtime": {"source": str(selected_alarm), "compile_command_occurrences": selected_count},
               "tools": {"eerecomp": file_identity(translator, sha256), "vu_recomp": file_identity(vu_tool, sha256)},
               "qualification": "Plain Release, no PGO/LTO; build success is not sustained driving acceptance"}
    write_json(artifact_dir / "build-receipt.json", receipt)
    print(f"Built {args.variant}: {binary}\nSHA-256: {identity['sha256']}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iso", required=True, type=Path, help="User-owned GT4 NTSC-U ISO with the pinned v2.00 CORE")
    parser.add_argument("--jobs", type=positive_jobs, default=4, help="Parallel compiler jobs (default: 4)")
    parser.add_argument("--work-dir", type=Path, help="Prepared working directory (default: .work in the project)")
    parser.add_argument("--variant", choices=("fixed", "baseline"), default="fixed")
    args = parser.parse_args()
    try:
        build(args)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Build stopped: {error}\n")


if __name__ == "__main__":
    main()
