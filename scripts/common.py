"""Shared paths, integrity checks and rootless build-container invocation."""
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import uuid

ROOT = Path(__file__).resolve().parents[1]


def work_root(value=None):
    return Path(value or os.environ.get("GT4_TUNING_WORK_DIR", ROOT / ".work")).expanduser().resolve()


def load_lock():
    lock = json.loads((ROOT / "sources.lock.json").read_text())
    if lock.get("schema_version") != 1:
        raise ValueError("Unsupported sources.lock.json schema")
    return lock


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run(command, cwd=None, env=None):
    command = [os.fspath(part) for part in command]
    print("+ " + shlex.join(command), flush=True)
    return subprocess.run(command, cwd=cwd, env=env, check=True)


def sdk_run(work, command, cwd=None):
    work = Path(work).resolve()
    headers = work / "sources/Vulkan-Headers"
    if not headers.is_dir():
        raise ValueError("Vulkan-Headers is missing; run scripts/setup.py first")
    invocation = ["podman", "run", "--rm", "--network=none", "--userns=keep-id",
                  "--security-opt=label=disable", "--volume", f"{work}:{work}:rw",
                  "--volume", f"{headers}:/opt/gt4-vulkan-headers:ro",
                  "--workdir", str(Path(cwd or work).resolve()), load_lock()["sdk"]["image"]]
    if os.environ.get("GT4_TUNING_CID_DIR"):
        cid_directory = Path(os.environ["GT4_TUNING_CID_DIR"]).resolve()
        cid_directory.mkdir(parents=True, exist_ok=True)
        invocation[2:2] = ["--cidfile", str(cid_directory / (uuid.uuid4().hex + ".cid"))]
    return run(invocation + list(command))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n")
    temporary.replace(path)


def verify_file(path, identity):
    path = Path(path)
    if (not path.is_file() or path.stat().st_size != identity["size_bytes"]
            or sha256(path) != identity["sha256"]):
        raise ValueError(f"File does not match its recorded identity: {path}")


def tree_inventory(root):
    result = {}
    for path in sorted(Path(root).rglob("*")):
        relative = path.relative_to(root).as_posix()
        if path.is_symlink():
            result[relative] = {"symlink": os.readlink(path)}
        elif path.is_file():
            result[relative] = {"sha256": sha256(path), "size_bytes": path.stat().st_size}
    return result


def verify_tree(root, expected):
    if tree_inventory(root) != expected:
        raise ValueError(f"Files differ from the recorded package inventory: {root}")


def verify_prepared_sources(work, names):
    # Reuse setup's source verifier without fetching or creating directories.
    from setup import checkout
    work = Path(work)
    locations = {"gt4": work / "sources/gt4", "donor": work / "sources/gt4/private/references/ps2-web-recomp",
                 "sdl": work / "sources/SDL-g29", "vulkan_headers": work / "sources/Vulkan-Headers"}
    lock = load_lock()
    for name in names:
        source = locations[name]
        if not (source / ".git/gt4-tuning-source.json").is_file():
            raise ValueError(f"Prepared source is missing: {name}; run scripts/setup.py first")
        checkout(source, lock[name])


def active_programs():
    names = {"gt4", "gt4-spec2", "gt4_linux_window", "gt4recomp", "gt4.exe", "gt4-spec2.exe",
             "gt4recomp.exe", "gt4vulkan.exe", "gt4vulkan-spec2.exe"}
    active = []
    for process in Path("/proc").glob("[0-9]*"):
        try:
            if process.stat().st_uid != os.getuid() or int(process.name) == os.getpid():
                continue
            found = {Path(os.readlink(process / "exe")).name.casefold(),
                     (process / "comm").read_text().strip().casefold()}
            arguments = (process / "cmdline").read_bytes().split(b"\0")
            found.update(Path(os.fsdecode(value).replace("\\", "/")).name.casefold()
                         for value in arguments if value.lower().endswith(b".exe"))
            if found & names:
                active.append(int(process.name))
        except OSError:
            pass
    return active
