#!/usr/bin/env python3
"""Start the existing native launcher with the local-build integration enabled."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from common import active_programs

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    import hashlib
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_resources(root, manifest):
    required = {"usr/bin/GT4Recomp", "scripts/launcher_bootstrap.py", "scripts/launcher_build.py", "sources.lock.json"}
    if not required.issubset(manifest["files"]):
        raise ValueError("Faltan componentes del launcher en el paquete")
    for relative, expected in manifest["files"].items():
        path = root / relative
        if (Path(relative).is_absolute() or ".." in Path(relative).parts or path.is_symlink()
                or not path.is_file() or path.stat().st_size != expected["size_bytes"]
                or digest(path) != expected["sha256"]):
            raise ValueError("El paquete del launcher está incompleto o cambió: " + relative)


def desktop_quote(value):
    value = str(value).replace("%", "%%")
    value = value.replace("\\", "\\\\\\\\").replace('"', '\\\\"').replace("`", "\\\\`").replace("$", "\\\\$")
    return '"' + value + '"'


def data_base():
    value = os.environ.get("XDG_DATA_HOME")
    root = Path(value).expanduser() if value and Path(value).is_absolute() else Path.home() / ".local/share"
    return root / "gt4-recomp-tunning"


def install_program(resources, base):
    manifest_path = resources / "release-files.json"
    manifest = json.loads(manifest_path.read_text())
    if manifest.get("schema_version") != 1:
        raise ValueError("El formato del launcher no es compatible")
    if not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z.+-]*", manifest.get("version", "")):
        raise ValueError("La versión del paquete no es válida")
    check_resources(resources, manifest)
    key = digest(manifest_path)[:16]
    target = base / "programs" / (manifest["version"] + "-" + key)
    if target.exists():
        check_resources(target, manifest)
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix=".preparing-", dir=target.parent))
    try:
        for relative in manifest["files"]:
            output = temporary / relative
            output.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(resources / relative, output)
        shutil.copy2(manifest_path, temporary / manifest_path.name)
        check_resources(temporary, manifest)
        try:
            temporary.rename(target)
        except FileExistsError:
            check_resources(target, manifest)
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)
    return target


def register_shortcut(program):
    config = os.environ.get("XDG_DATA_HOME")
    root = Path(config) if config and Path(config).is_absolute() else Path.home() / ".local/share"
    directory = root / "applications"
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / "gt4-recomp-tunning.desktop"
    marker = "X-GT4-Tunning-Managed=true"
    fallback = 0
    while destination.exists() or destination.is_symlink():
        if (not destination.is_symlink() and destination.is_file()
                and marker in destination.read_text(errors="replace")):
            break
        fallback += 1
        suffix = "" if fallback == 1 else "-" + str(fallback)
        destination = directory / ("gt4-recomp-tunning-" + program.name + suffix + ".desktop")
    command = " ".join(desktop_quote(arg) for arg in [sys.executable, program / "scripts/launcher_bootstrap.py", "--installed"])
    content = ("[Desktop Entry]\nType=Application\nName=GT4 Recomp Tunning\n"
               "Comment=GT4Recomp para Linux con preparación integrada\n"
               f"Exec={command}\nIcon={program / 'assets/icon.svg'}\nTerminal=false\nCategories=Game;\n{marker}\n")
    temporary = destination.with_suffix(".desktop.tmp")
    temporary.write_text(content)
    temporary.replace(destination)
    destination.chmod(0o755)
    return destination


def environment(program, base):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GT4_", "PS2_", "GT4RECOMP_"))}
    for name in ["APPIMAGE", "ARGV0", "LD_PRELOAD", "LD_LIBRARY_PATH", "GTK_PATH", "GTK_EXE_PREFIX", "GTK_DATA_PREFIX"]:
        env.pop(name, None)
    profile = base / "profile"
    host_xdg = {name: os.environ.get(name) for name in ["XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"]}
    env.update({"APPDIR": str(program), "XDG_DATA_HOME": str(profile / "data-home"),
                "XDG_CONFIG_HOME": str(profile / "config-home"), "XDG_CACHE_HOME": str(profile / "cache-home"),
                "GT4_TUNING_BUILDER": str(program / "scripts/launcher_build.py"),
                "GT4_TUNING_HOST_XDG": json.dumps(host_xdg)})
    for name in ["XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"]:
        Path(env[name]).mkdir(parents=True, exist_ok=True)
    locations = [Path("/usr/lib64"), Path("/usr/lib/x86_64-linux-gnu"), Path("/usr/lib")]
    env["LD_LIBRARY_PATH"] = ":".join(str(p) for p in locations if p.is_dir()) + ":" + str(program / "usr/lib")
    return env


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resources", type=Path, default=ROOT)
    parser.add_argument("--installed", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        raise ValueError("Se necesita Python 3.11 o posterior en Linux")
    if not args.check and active_programs():
        raise ValueError("Cierra el juego o launcher GT4Recomp que ya está abierto antes de iniciar otro")
    base = data_base()
    if args.installed:
        program = ROOT
        check_resources(program, json.loads((program / "release-files.json").read_text()))
    else:
        program = install_program(args.resources.resolve(), base)
    env = environment(program, base)
    executable = program / "usr/bin/GT4Recomp"
    check = subprocess.run(["ldd", "-r", executable], env=env, capture_output=True, text=True)
    problems = [line.strip() for line in (check.stdout + check.stderr).splitlines() if "not found" in line or "undefined symbol" in line]
    if check.returncode or problems:
        raise ValueError("Faltan bibliotecas GTK3/WebKitGTK 4.1: " + "; ".join(problems[:8]))
    if args.check:
        print(json.dumps({"program": str(program), "data": str(base), "dependencies": "ok", "integration": "native launcher"}))
        return
    register_shortcut(program)
    process = subprocess.run([executable], cwd=program / "usr", env=env)
    raise SystemExit(process.returncode)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        message = "No se pudo abrir GT4 Recomp Tunning: " + str(error)
        if "--check" not in sys.argv and shutil.which("kdialog"):
            subprocess.run(["kdialog", "--error", message])
        elif "--check" not in sys.argv and shutil.which("zenity"):
            subprocess.run(["zenity", "--error", "--text=" + message])
        print(message, file=sys.stderr)
        raise SystemExit(1)
