"""Offline checks for source integrity and publication boundaries; no game data."""
import contextlib
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import common  # noqa: E402
from common import verify_file  # noqa: E402

specification = importlib.util.spec_from_file_location("tuning_setup", ROOT / "scripts/setup.py")
setup = importlib.util.module_from_spec(specification)
specification.loader.exec_module(setup)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(directory, *arguments, input=None):
    return subprocess.run(
        ["git", "-C", str(directory), *arguments], input=input,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
    ).stdout


class FileIntegrityTests(unittest.TestCase):
    def test_same_size_change_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="gt4 integrity ") as folder:
            path = Path(folder) / "source.dat"
            path.write_bytes(b"reviewed content")
            identity = {"size_bytes": path.stat().st_size, "sha256": digest(path)}
            verify_file(path, identity)
            path.write_bytes(b"modified content")
            self.assertEqual(path.stat().st_size, identity["size_bytes"])
            with self.assertRaises(ValueError):
                verify_file(path, identity)


@unittest.skipUnless(shutil.which("git"), "Git is required for local source fixtures")
class CheckoutIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="gt4 source fixture ")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.origin = self.root / "origin"
        self.origin.mkdir()
        git(self.origin, "init", "--quiet")
        (self.origin / "original.txt").write_text("public fixture\n")
        git(self.origin, "add", "original.txt")
        git(self.origin, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "-c", "commit.gpgsign=false", "commit", "--quiet", "-m", "fixture")
        self.published = self.root / "published"
        self.published.mkdir()
        self.patch_file = self.published / "added-file.patch"
        self.patch_file.write_text(
            "diff --git a/added.txt b/added.txt\n"
            "new file mode 100644\n"
            "--- /dev/null\n"
            "+++ b/added.txt\n"
            "@@ -0,0 +1 @@\n"
            "+reviewed\n"
        )
        self.pin = {
            "url": str(self.origin),
            "revision": git(self.origin, "rev-parse", "HEAD").decode().strip(),
            "patches": [{"path": self.patch_file.name, "sha256": digest(self.patch_file)}],
        }
        self.checkout = self.root / "checkout"

    def test_reuse_rejects_changed_file_added_by_patch(self):
        with patch.object(setup, "ROOT", self.published), contextlib.redirect_stdout(io.StringIO()):
            setup.checkout(self.checkout, self.pin)
            setup.checkout(self.checkout, self.pin)
            (self.checkout / "added.txt").write_text("tampered\n")
            with self.assertRaises(ValueError):
                setup.checkout(self.checkout, self.pin)

    def test_modified_published_patch_is_rejected_before_checkout(self):
        self.patch_file.write_text(self.patch_file.read_text() + "\n")
        with patch.object(setup, "ROOT", self.published):
            with self.assertRaises(ValueError):
                setup.checkout(self.checkout, self.pin)
        self.assertFalse(self.checkout.exists())


class ReferenceReuseTests(unittest.TestCase):
    def test_reuse_rejects_changed_launcher_and_symlink(self):
        with tempfile.TemporaryDirectory(prefix="gt4 reference fixture ") as folder:
            work = Path(folder)
            image = work / "downloads/reference.AppImage"
            image.parent.mkdir()
            image.write_bytes(b"non-executable test fixture")
            pin = {"filename": image.name, "size_bytes": image.stat().st_size,
                   "sha256": digest(image)}
            appdir = work / "reference/squashfs-root"

            def extract_fixture(command, cwd=None):
                self.assertEqual(command, [image, "--appimage-extract"])
                self.assertEqual(cwd, work / "reference")
                (appdir / "usr/bin/game/shaders").mkdir(parents=True)
                (appdir / "usr/bin/GT4Recomp").write_bytes(b"reviewed launcher")
                (appdir / "usr/bin/game/shaders/raster.spv").write_bytes(b"fixture shader")
                (appdir / "usr/bin/loader-link").symlink_to("GT4Recomp")

            with patch.object(setup, "run", side_effect=extract_fixture) as extractor:
                setup.reference_image(work, pin)
                setup.reference_image(work, pin)
                self.assertEqual(extractor.call_count, 1)
                launcher = appdir / "usr/bin/GT4Recomp"
                launcher.write_bytes(b"modified launcher")
                with self.assertRaises(ValueError):
                    setup.reference_image(work, pin)
                launcher.write_bytes(b"reviewed launcher")
                link = appdir / "usr/bin/loader-link"
                link.unlink()
                link.symlink_to("game/shaders/raster.spv")
                with self.assertRaises(ValueError):
                    setup.reference_image(work, pin)


class ActiveGameTests(unittest.TestCase):
    def test_detects_gt4_under_wine_without_blocking_unrelated_wine(self):
        with tempfile.TemporaryDirectory(prefix="gt4 process fixture ") as folder:
            process_root = Path(folder)
            game_pid = os.getpid() + 100000
            for pid, executable in [(game_pid, b"GT4.EXE"), (game_pid + 1, b"notepad.exe")]:
                process = process_root / str(pid)
                process.mkdir()
                (process / "exe").symlink_to("/usr/bin/wine64-preloader")
                (process / "comm").write_text("wine64-preloader\n")
                (process / "cmdline").write_bytes(
                    b"wine64-preloader\0C:\\Games\\GT4Recomp\\" + executable + b"\0")

            def paths(value):
                return process_root if value == "/proc" else Path(value)

            with patch.object(common, "Path", side_effect=paths):
                self.assertEqual(common.active_programs(), [game_pid])


@unittest.skipUnless(shutil.which("git"), "Git is required to check publication rules")
class PublicationBoundaryTests(unittest.TestCase):
    def test_git_excludes_private_artifacts_but_keeps_recipe(self):
        with tempfile.TemporaryDirectory(prefix="gt4 publication fixture ") as folder:
            root = Path(folder)
            git(root, "init", "--quiet")
            git(root, "config", "core.excludesFile", os.devnull)
            shutil.copy2(ROOT / ".gitignore", root / ".gitignore")
            excluded = ["disc.iso", "disc.ISO", "game.ELF", "private/card.ps2",
                        "logs/game.log", ".work/sources/output.bin", "dist/game",
                        "gt4-linux/README.md", "gt4-staticrecomp/README.md"]
            public = ["README.md", "sources.lock.json", "scripts/setup.py",
                      "patches/sdl/0002-lg4ff-unsigned-effect-iterations.patch"]
            paths = excluded + public
            result = git(root, "check-ignore", "--no-index", "-z", "--stdin",
                         input="\0".join(paths).encode() + b"\0")
            observed = {name.decode() for name in result.split(b"\0") if name}
            self.assertEqual(observed, set(excluded))


if __name__ == "__main__":
    unittest.main()
