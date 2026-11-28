"""The downloaded launcher must persist its own code without touching game data."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import launcher_bootstrap as bootstrap


class PersistentLauncherTests(unittest.TestCase):
    def fixture(self, root):
        resources = root / "downloaded.AppDir"
        contents = {"usr/bin/GT4Recomp": b"generic launcher fixture", "scripts/launcher_bootstrap.py": b"bootstrap",
                    "scripts/launcher_build.py": b"builder", "sources.lock.json": b"{}"}
        entries = {}
        for relative, value in contents.items():
            path = resources / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(value)
            entries[relative] = {"sha256": bootstrap.digest(path), "size_bytes": len(value)}
        manifest = {"schema_version": 1, "version": "0.1.0", "files": entries}
        (resources / "release-files.json").write_text(json.dumps(manifest))
        return resources, root / "user-data", manifest

    def test_program_survives_removal_of_download_and_preserves_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            resources, base, manifest = self.fixture(root)
            save = base / "profile/card.ps2"
            save.parent.mkdir(parents=True)
            save.write_bytes(b"existing save fixture")
            installed = bootstrap.install_program(resources, base)
            self.assertEqual(installed, bootstrap.install_program(resources, base))
            import shutil
            shutil.rmtree(resources)
            bootstrap.check_resources(installed, manifest)
            self.assertEqual(save.read_bytes(), b"existing save fixture")

    def test_altered_installed_code_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            resources, base, _ = self.fixture(Path(temporary))
            installed = bootstrap.install_program(resources, base)
            (installed / "scripts/launcher_build.py").write_bytes(b"altered")
            with self.assertRaises(ValueError):
                bootstrap.install_program(resources, base)

    def test_version_cannot_escape_program_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            resources, base, manifest = self.fixture(Path(temporary))
            manifest["version"] = "../../outside"
            (resources / "release-files.json").write_text(json.dumps(manifest))
            with self.assertRaises(ValueError):
                bootstrap.install_program(resources, base)
            self.assertFalse(base.exists())


if __name__ == "__main__":
    unittest.main()
