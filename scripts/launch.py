#!/usr/bin/env python3
"""Launch the locally built native GUI with persistent isolated user data."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys

from common import active_programs, verify_tree, work_root


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-dir", type=Path)
    parser.add_argument("--variant", choices=["fixed", "baseline"], default="fixed")
    parser.add_argument("--check", action="store_true", help="Verify private package and host dependencies without starting GUI")
    args = parser.parse_args()
    active = active_programs()
    if active:
        parser.error("Close the active GT4Recomp game/launcher normally first (PID " + ", ".join(map(str, active)) + ")")
    work = work_root(args.work_dir)
    manifest_path = work / "installations" / (args.variant + ".json")
    if not manifest_path.is_file():
        parser.error("Local package missing; follow README setup, build and package steps first")
    manifest = json.loads(manifest_path.read_text())
    if manifest.get("schema_version") != 1:
        raise ValueError("Unsupported installation manifest")
    appdir = Path(manifest["appdir"])
    verify_tree(appdir, manifest["inventory"])
    iso = Path(manifest["iso"]["path"])
    if (iso.stat().st_size, iso.stat().st_mtime_ns) != (manifest["iso"]["size_bytes"], manifest["iso"]["mtime_ns"]):
        raise ValueError("Linked ISO moved or changed; keep it unchanged or prepare a fresh work directory")
    profile = Path(manifest["profile"])
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(("GT4_", "PS2_", "GT4RECOMP_"))}
    for key in ["APPIMAGE", "ARGV0", "LD_PRELOAD", "LD_LIBRARY_PATH", "GTK_PATH", "GTK_EXE_PREFIX",
                "GTK_DATA_PREFIX", "GDK_PIXBUF_MODULE_FILE", "GIO_MODULE_DIR", "WEBKIT_EXEC_PATH"]:
        env.pop(key, None)
    # Use one complete host GTK/WebKit stack. The launcher's game spawn prepends
    # game/lib separately, selecting the private corrected SDL for the game.
    host_libraries = [Path("/usr/lib64"), Path("/usr/lib/x86_64-linux-gnu"), Path("/usr/lib")]
    env.update({"APPDIR": str(appdir), "XDG_DATA_HOME": str(profile / "data-home"),
                "XDG_CONFIG_HOME": str(profile / "config-home"), "XDG_CACHE_HOME": str(profile / "cache-home"),
                "LD_LIBRARY_PATH": ":".join(str(path) for path in host_libraries if path.is_dir()) + ":" + str(appdir / "usr/lib")})
    for key in ["XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"]:
        Path(env[key]).mkdir(parents=True, exist_ok=True)
    executable = appdir / "usr/bin/GT4Recomp"
    dependency_check = subprocess.run(["ldd", "-r", str(executable)], env=env, capture_output=True, text=True)
    output = dependency_check.stdout + dependency_check.stderr
    problems = [line.strip() for line in output.splitlines() if "not found" in line or "undefined symbol" in line]
    if dependency_check.returncode or problems:
        raise ValueError("Host GTK3/WebKitGTK 4.1 dependencies are unavailable: " + "; ".join(problems[:8]))
    print("Variant:", args.variant, "| profile:", profile, flush=True)
    if args.check:
        print("Package identity, ISO metadata and host library checks passed. No GUI launched.")
        return
    logs = work / "logs"
    logs.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    with (logs / ("launcher-" + stamp + ".log")).open("w") as log:
        process = subprocess.run([str(executable)], cwd=appdir / "usr", env=env, stdout=log, stderr=subprocess.STDOUT)
    raise SystemExit(process.returncode)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        print(f"launch: {error}", file=sys.stderr)
        raise SystemExit(1)
