#!/usr/bin/env python3
"""Build a private game runtime for the existing native GT4Recomp launcher."""
import argparse
import ctypes.util
from datetime import datetime, timezone
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import queue
import re
import select
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
SHADERS = {name + ".spv" for name in
           ("upload", "copy_read", "copy_write", "load_clut", "display", "raster", "resolve", "snapshot", "decode")}


class BuildError(RuntimeError):
    pass


class BuildCancelled(BuildError):
    pass


def tool_environment():
    """Build tools use the user's container cache, separate from game-profile XDG."""
    environment = os.environ.copy()
    stored = environment.get("GT4_TUNING_HOST_XDG")
    if stored is not None:
        original = json.loads(stored)
        for name in ("XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
            value = original.get(name)
            if value is None:
                environment.pop(name, None)
            elif isinstance(value, str):
                environment[name] = value
            else:
                raise ValueError("La configuración XDG original no es válida")
    return environment


def sha256(path, cancelled=None):
    result = hashlib.sha256()
    with Path(path).open("rb") as source:
        while block := source.read(1024 * 1024):
            if cancelled is not None and cancelled.is_set():
                raise BuildCancelled("Preparación cancelada; tus partidas se conservan.")
            result.update(block)
    return result.hexdigest()


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        temporary.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def preflight(data_root, iso=None):
    errors, warnings = [], []
    if platform.system() != "Linux" or platform.machine().lower() not in {"x86_64", "amd64"}:
        errors.append("Esta preparación necesita Linux x86-64.")
    if sys.version_info < (3, 11):
        errors.append("Se necesita Python 3.11 o posterior.")
    if importlib.util.find_spec("venv") is None or importlib.util.find_spec("ensurepip") is None:
        errors.append("Falta soporte Python venv/ensurepip en el sistema.")
    for command in ("git", "curl", "podman"):
        if shutil.which(command) is None:
            errors.append(f"Falta {command}; debe estar instalado para preparar el juego.")
    for library in ("gtk-3", "webkit2gtk-4.1"):
        if ctypes.util.find_library(library) is None:
            errors.append("Falta la biblioteca del sistema " + library + ".")
    try:
        target = Path(data_root).expanduser().resolve()
        ancestor = target
        while not ancestor.exists():
            ancestor = ancestor.parent
        if not ancestor.is_dir() or not os.access(ancestor, os.W_OK | os.X_OK):
            errors.append("No se puede escribir en la carpeta de datos del launcher.")
        if target.exists() and not target.is_dir():
            errors.append("La ruta de datos del launcher no es una carpeta.")
        free = shutil.disk_usage(ancestor).free / 1024 ** 3
        if free < 20:
            warnings.append(f"Hay {free:.1f} GiB libres; la descarga y compilación pueden necesitar más espacio.")
    except (OSError, ValueError) as error:
        errors.append(str(error))
    if iso is not None and (not Path(iso).is_file() or not os.access(iso, os.R_OK)):
        errors.append("No se puede leer la ISO elegida.")
    if shutil.which("podman"):
        try:
            result = subprocess.run(["podman", "info", "--format", "json"], capture_output=True, text=True, timeout=20, env=tool_environment())
            info = json.loads(result.stdout) if result.returncode == 0 else {}
            if result.returncode or not info.get("host", {}).get("security", {}).get("rootless"):
                errors.append("Podman no está disponible en modo rootless para tu usuario.")
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            errors.append("No se pudo comprobar Podman: " + str(error))
    return {"ok": not errors, "errors": errors, "warnings": warnings}


def listen_for_cancel(descriptor, cancelled, finished, cancel_on_eof=False):
    """Use raw reads so a daemon never holds stdin's buffered lock at shutdown."""
    pending = b""
    while not finished.is_set():
        try:
            readable, _, _ = select.select([descriptor], [], [], 0.2)
            if not readable:
                continue
            chunk = os.read(descriptor, 4096)
            if not chunk:
                if cancel_on_eof:
                    cancelled.set()
                return
            pending += chunk
            while b"\n" in pending:
                line, pending = pending.split(b"\n", 1)
                if line.strip().lower() == b"cancel":
                    cancelled.set()
                    return
            pending = pending[-4096:]
        except (OSError, ValueError):
            return


class RuntimeBuilder:
    def __init__(self, iso, data_root, jobs=4, root=ROOT, emit=None, checker=preflight, source_verifier=None):
        self.iso = Path(iso).expanduser().resolve()
        self.data_root = Path(data_root).expanduser().resolve()
        self.base = self.data_root / "tuning-build"
        self.root = Path(root).resolve()
        self.jobs = jobs
        self.emit_callback = emit or self.stdout_event
        self.checker = checker
        self.source_verifier = source_verifier
        self.cancelled = threading.Event()
        self.attempt = None
        self.log_path = None
        self.process = None

    def stdout_event(self, event):
        try:
            print(json.dumps(event, ensure_ascii=False), flush=True)
        except BrokenPipeError:
            self.cancelled.set()

    def emit(self, event, **fields):
        self.emit_callback({"event": event, **fields})

    def request_cancel(self, *_):
        self.cancelled.set()

    def check_cancel(self):
        if self.cancelled.is_set():
            raise BuildCancelled("Preparación cancelada; tus partidas y runtime anterior se conservan.")

    def log(self, message):
        message = message.rstrip("\n")
        if self.log_path:
            with self.log_path.open("a", encoding="utf-8") as output:
                output.write(message + "\n")
        self.emit("log", message=message)

    def identity(self, path):
        path = Path(path)
        if path.is_symlink() or not path.is_file():
            raise BuildError("Falta un archivo regular esperado: " + str(path))
        before = path.stat()
        value = {"path": str(path.resolve()), "size_bytes": before.st_size,
                 "mtime_ns": before.st_mtime_ns, "sha256": sha256(path, self.cancelled)}
        after = path.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise BuildError("Un archivo cambió mientras se verificaba: " + str(path))
        return value

    def verify_file(self, path, expected):
        actual = self.identity(path)
        if any(actual[key] != expected[key] for key in ("size_bytes", "sha256")):
            raise BuildError("Un archivo no coincide con su recibo: " + str(path))
        return actual

    def stop_command(self):
        if self.attempt and shutil.which("podman"):
            for cidfile in (self.attempt / "containers").glob("*.cid"):
                try:
                    if re.fullmatch(r"[a-fA-F0-9]{64}", cidfile.read_text().strip()):
                        subprocess.run(["podman", "stop", "--time", "3", "--cidfile", str(cidfile)],
                                       capture_output=True, timeout=12, env=tool_environment())
                except (OSError, subprocess.TimeoutExpired):
                    pass
        process = self.process
        if process is None:
            return
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            return
        until = time.monotonic() + 3
        while time.monotonic() < until:
            process.poll()
            try:
                os.killpg(process.pid, 0)
            except ProcessLookupError:
                break
            time.sleep(0.05)
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            process.wait(timeout=4)
        except subprocess.TimeoutExpired:
            pass

    def command(self, arguments, environment):
        self.check_cancel()
        self.process = subprocess.Popen(list(map(str, arguments)), cwd=self.root, env=environment,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                        encoding="utf-8", errors="replace", bufsize=1, start_new_session=True)
        process, output = self.process, queue.Queue()

        def read_output():
            try:
                for line in process.stdout:
                    output.put(line)
            finally:
                output.put(None)

        reader = threading.Thread(target=read_output, daemon=True)
        reader.start()
        ended = False
        try:
            while not ended or process.poll() is None:
                if self.cancelled.is_set():
                    self.stop_command()
                    raise BuildCancelled("Preparación cancelada; se conservan los datos anteriores.")
                try:
                    line = output.get(timeout=0.1)
                except queue.Empty:
                    continue
                if line is None:
                    ended = True
                else:
                    self.log(line)
            code = process.wait()
            if code:
                raise BuildError(f"La etapa terminó con código {code}. Puedes volver a intentarlo; el registro se conserva.")
        finally:
            if process.poll() is None:
                self.stop_command()
            process.stdout.close()
            reader.join(timeout=1)
            self.process = None
        self.check_cancel()

    def cached_runtime(self, lock_hash):
        path = self.base / "active-runtime.json"
        if not path.is_file():
            return None
        try:
            cache = json.loads(path.read_text())
            if (not isinstance(cache, dict) or cache.get("schema_version") != 1
                    or cache["source_lock_sha256"] != lock_hash):
                return None
            if self.identity(self.iso) != cache["iso"]:
                return None
            game = Path(cache["game_dir"]).resolve()
            required = {"gt4", "lib/libSDL3.so.0", "tunning-runtime.json"} | {"shaders/" + name for name in SHADERS}
            if (not game.is_dir() or (self.base / "attempts").resolve() not in game.parents
                    or not required.issubset(cache["files"])):
                return None
            actual_files = {p.relative_to(game).as_posix() for p in game.rglob("*") if p.is_file() or p.is_symlink()}
            if actual_files != set(cache["files"]):
                return None
            for relative, expected in cache["files"].items():
                candidate = Path(relative)
                if candidate.is_absolute() or ".." in candidate.parts:
                    return None
                self.verify_file(game / candidate, expected)
            return game
        except (OSError, ValueError, KeyError, TypeError, BuildError) as error:
            if isinstance(error, BuildCancelled):
                raise
            self.log("El runtime anterior no coincide; se preparará otro sin borrarlo.")
            return None

    def verify_sources(self, work, environment):
        if self.source_verifier is not None:
            self.source_verifier(work)
            return
        code = ("import sys; from pathlib import Path; sys.path.insert(0,sys.argv[1]); "
                "from common import verify_prepared_sources; "
                "verify_prepared_sources(Path(sys.argv[2]),['gt4','donor','sdl','vulkan_headers'])")
        self.command([sys.executable, "-I", "-c", code, self.root / "scripts", work], environment)

    def assemble_runtime(self, work, lock, environment):
        build = json.loads((work / "artifacts/fixed/build-receipt.json").read_text())
        runtime = json.loads((work / "runtime/provenance.json").read_text())
        canonical_lock = hashlib.sha256(json.dumps(lock, sort_keys=True).encode()).hexdigest()
        if (build.get("schema_version") != 1 or build.get("variant") != "fixed"
                or not {"direct-h-shifter-v1", "direct-h-shifter-replay-v1", "manual-clutch-v1", "manual-clutch-replay-v3", "manual-clutch-awd-v1", "manual-clutch-replay-v4", "manual-clutch-center-v1", "manual-clutch-replay-v5", "manual-clutch-transfer-v1", "manual-clutch-replay-v6"}.issubset(build.get("features", []))
                or build["source"]["lock_sha256"] != canonical_lock
                or build["source"]["locked_source"] != lock["gt4"]
                or build["source"]["head"] != lock["gt4"]["revision"] or build["sdk"] != lock["sdk"]
                or runtime.get("schema_version") != 1 or runtime["source_commit"] != lock["sdl"]["revision"]
                or runtime["patches"] != lock["sdl"]["patches"]
                or runtime["source_files"] != lock["sdl"]["final_sources"]
                or runtime["sdk_image"] != lock["sdk"]["image"]):
            raise BuildError("Los recibos no corresponden a las fuentes fijadas de este launcher.")
        self.verify_sources(work, environment)
        iso = self.identity(self.iso)
        if iso != build["iso"]:
            raise BuildError("La ISO cambió desde la compilación; no se activará este runtime.")
        for key in ("core", "elf"):
            path = Path(build[key]["path"]).resolve()
            if work not in path.parents:
                raise BuildError("El recibo de datos generados apunta fuera del intento.")
            self.verify_file(path, build[key])
        binary = work / "artifacts/fixed/gt4_linux_window"
        if Path(build["binary"]["path"]).resolve() != binary:
            raise BuildError("La ruta del ejecutable no corresponde al intento.")
        self.verify_file(binary, build["binary"])
        library = work / "runtime/libSDL3.so.0"
        self.verify_file(library, runtime["artifact"])
        shader_dir = Path(build["shaders"]["directory"]).resolve()
        if work not in shader_dir.parents or set(build["shaders"]["files"]) != SHADERS:
            raise BuildError("El recibo no contiene los nueve shaders esperados.")
        files = {"gt4": (binary, build["binary"]), "lib/libSDL3.so.0": (library, runtime["artifact"])}
        files.update({"shaders/" + name: (shader_dir / name, identity)
                      for name, identity in build["shaders"]["files"].items()})
        if "license" in runtime:
            license_path = work / "runtime" / runtime["license"]["file"]
            if work not in license_path.resolve().parents:
                raise BuildError("El recibo de licencia apunta fuera del intento.")
            # SDL provenance records a license hash, without an artifact size.
            # Verify that hash before using its measured size for the copy.
            license_identity = self.identity(license_path)
            if license_identity["sha256"] != runtime["license"]["sha256"]:
                raise BuildError("La licencia SDL no coincide con su recibo.")
            files["lib/SDL3-LICENSE.txt"] = (license_path, license_identity)
        game = self.attempt / "game"
        game.mkdir()
        inventory = {}
        for relative, (source, identity) in files.items():
            self.check_cancel()
            self.verify_file(source, identity)
            target = game / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            checked = self.verify_file(target, identity)
            inventory[relative] = {key: checked[key] for key in ("size_bytes", "sha256")}
        (game / "gt4").chmod((game / "gt4").stat().st_mode | 0o100)
        marker = game / "tunning-runtime.json"
        atomic_json(marker, {"schema_version": 1, "features": ["direct-h-shifter-v1", "direct-h-shifter-replay-v1", "manual-clutch-v1", "manual-clutch-replay-v3", "manual-clutch-awd-v1", "manual-clutch-replay-v4", "manual-clutch-center-v1", "manual-clutch-replay-v5", "manual-clutch-transfer-v1", "manual-clutch-replay-v6"],
                            "source_lock_sha256": sha256(self.root / "sources.lock.json", self.cancelled)})
        checked_marker = self.identity(marker)
        inventory[marker.name] = {key: checked_marker[key] for key in ("size_bytes", "sha256")}
        # Recheck inputs after copying, before making this the reusable runtime.
        self.verify_sources(work, environment)
        if self.identity(self.iso) != iso:
            raise BuildError("La ISO cambió mientras se preparaba el runtime.")
        return game, inventory, iso

    def build(self):
        self.check_cancel()
        if not self.iso.is_file():
            raise BuildError("No se puede leer la ISO elegida.")
        lock_path = self.root / "sources.lock.json"
        lock = json.loads(lock_path.read_text())
        lock_hash = sha256(lock_path, self.cancelled)
        self.base.mkdir(parents=True, exist_ok=True)
        lock_file = self.base / ".build.lock"
        if lock_file.is_symlink():
            raise BuildError("La ruta de bloqueo no es válida.")
        with lock_file.open("a+") as guard:
            try:
                fcntl.flock(guard.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise BuildError("Ya hay otra preparación del juego en curso.") from error
            cached = self.cached_runtime(lock_hash)
            if cached is not None:
                self.emit("done", game_dir=str(cached), cached=True)
                return cached
            report = self.checker(self.data_root, self.iso)
            if not report["ok"]:
                raise BuildError("\n".join(report["errors"]))
            for message in report.get("warnings", []):
                self.log(message)
            self.check_cancel()
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + "-" + uuid.uuid4().hex[:8]
            self.attempt = self.base / "attempts" / stamp
            work = self.attempt / "work"
            (self.attempt / "logs").mkdir(parents=True)
            (self.attempt / "containers").mkdir()
            self.log_path = self.attempt / "logs/build.log"
            environment = tool_environment()
            environment.pop("GT4_TUNING_WORK_DIR", None)
            environment["GT4_TUNING_CID_DIR"] = str(self.attempt / "containers")
            environment["PYTHONUNBUFFERED"] = "1"
            commands = [
                ("Descargando y verificando componentes", [sys.executable, self.root / "scripts/setup.py", "--work-dir", work]),
                ("Preparando el soporte del volante", [sys.executable, self.root / "scripts/build_sdl.py", "--work-dir", work, "--jobs", str(self.jobs)]),
                ("Construyendo el juego desde tu ISO", [sys.executable, self.root / "scripts/build.py", "--work-dir", work, "--iso", self.iso, "--jobs", str(self.jobs)]),
            ]
            atomic_json(self.attempt / "state.json", {"status": "building"})
            try:
                for number, (message, command) in enumerate(commands, 1):
                    self.emit("step", step=number, total=3, message=message)
                    self.command(command, environment)
                self.check_cancel()
                self.log("Verificando el runtime preparado.")
                game, inventory, iso = self.assemble_runtime(work, lock, environment)
                self.check_cancel()
                atomic_json(self.base / "active-runtime.json", {"schema_version": 1, "game_dir": str(game),
                            "iso": iso, "source_lock_sha256": lock_hash, "files": inventory})
                atomic_json(self.attempt / "state.json", {"status": "ready"})
                self.emit("done", game_dir=str(game), cached=False)
                return game
            except BuildCancelled:
                self.stop_command()
                atomic_json(self.attempt / "state.json", {"status": "cancelled", "log": str(self.log_path)})
                raise
            except Exception:
                self.stop_command()
                atomic_json(self.attempt / "state.json", {"status": "failed", "log": str(self.log_path)})
                raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iso", type=Path)
    parser.add_argument("--data-root", type=Path, default=Path.home() / ".local/share/GT4Recomp/data")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--cancel-on-eof", action="store_true", help="Cancel if the native launcher closes its control pipe")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs debe ser mayor que cero")
    if args.preflight:
        result = preflight(args.data_root, args.iso)
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result["ok"] else 1
    if args.iso is None:
        parser.error("--iso es obligatorio para preparar el juego")
    builder = RuntimeBuilder(args.iso, args.data_root, args.jobs)
    for name in (signal.SIGINT, signal.SIGTERM):
        signal.signal(name, builder.request_cancel)
    finished = threading.Event()
    reader = threading.Thread(target=listen_for_cancel, args=(sys.stdin.fileno(), builder.cancelled, finished, args.cancel_on_eof), daemon=True)
    reader.start()
    try:
        builder.build()
        return 0
    except BuildCancelled as error:
        builder.emit("cancelled", message=str(error), log=str(builder.log_path or ""))
        return 130
    except (OSError, ValueError, KeyError, TypeError, BuildError) as error:
        builder.emit("error", message=str(error), log=str(builder.log_path or ""))
        return 1
    finally:
        finished.set()
        reader.join(timeout=0.5)


if __name__ == "__main__":
    raise SystemExit(main())
