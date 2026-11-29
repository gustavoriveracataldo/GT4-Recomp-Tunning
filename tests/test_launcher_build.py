"""Offline checks for native-launcher runtime preparation; no ISO or network."""
import hashlib
import json
import os
from pathlib import Path
import signal
import sys
import tempfile
import threading
import time
import unittest
import contextlib
import io
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import launcher_build as helper  # noqa: E402


FAKE_STAGE = r'''
import hashlib,json,pathlib,sys
root=pathlib.Path(__file__).resolve().parents[1]
work=pathlib.Path(sys.argv[sys.argv.index('--work-dir')+1])
work.mkdir(parents=True,exist_ok=True)
stage=pathlib.Path(__file__).name
control=json.loads((root/'control.json').read_text())
with (work/'calls.jsonl').open('a') as output:output.write(json.dumps({'stage':stage,'arguments':sys.argv[1:]})+'\n')
print('fixture stage '+stage,flush=True)
if control.get('fail')==stage:
 (work/'partial-output').write_text('incomplete')
 raise SystemExit(23)
lock=json.loads((root/'sources.lock.json').read_text())
def identity(path):
 return {'path':str(path),'size_bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
if stage=='build_sdl.py':
 library=work/'runtime/libSDL3.so.0';library.parent.mkdir(parents=True,exist_ok=True);library.write_bytes(b'fixture SDL runtime')
 license_file=work/'runtime/licenses/SDL3.txt';license_file.parent.mkdir();license_file.write_bytes(b'fixture SDL license')
 receipt={'schema_version':1,'source_commit':lock['sdl']['revision'],'patches':lock['sdl']['patches'],
          'source_files':lock['sdl']['final_sources'],'sdk_image':lock['sdk']['image'],'artifact':identity(library),
          'license':{'file':'licenses/SDL3.txt','sha256':identity(license_file)['sha256']}}
 if control.get('tamper_license'):license_file.write_bytes(b'altered SDL license')
 (work/'runtime/provenance.json').write_text(json.dumps(receipt))
if stage=='build.py':
 iso=pathlib.Path(sys.argv[sys.argv.index('--iso')+1]);s=iso.stat()
 binary=work/'artifacts/fixed/gt4_linux_window';binary.parent.mkdir(parents=True,exist_ok=True);binary.write_bytes(b'fixture game '+iso.read_bytes())
 core=work/'sources/gt4/private/CORE.GT4';core.parent.mkdir(parents=True,exist_ok=True);core.write_bytes(b'fixture CORE')
 elf=core.with_name('fixture.elf');elf.write_bytes(b'fixture ELF')
 directory=work/'sources/gt4/private/tuning-shaders';directory.mkdir(parents=True,exist_ok=True)
 shaders={}
 for name in ['upload','copy_read','copy_write','load_clut','display','raster','resolve','snapshot','decode']:
  path=directory/(name+'.spv');path.write_bytes(('fixture '+name).encode());shaders[path.name]=identity(path)
 receipt={'schema_version':1,'variant':'fixed','features':['direct-h-shifter-v1','direct-h-shifter-replay-v1','manual-clutch-v1','manual-clutch-replay-v3','manual-clutch-awd-v1','manual-clutch-replay-v4','manual-clutch-center-v1','manual-clutch-replay-v5','manual-clutch-transfer-v1','manual-clutch-replay-v6'],'binary':identity(binary),'core':identity(core),'elf':identity(elf),
          'iso':{**identity(iso),'mtime_ns':s.st_mtime_ns},'source':{'head':lock['gt4']['revision'],'locked_source':lock['gt4'],
          'lock_sha256':hashlib.sha256(json.dumps(lock,sort_keys=True).encode()).hexdigest()},'sdk':lock['sdk'],
          'shaders':{'directory':str(directory),'files':shaders}}
 if control.get('tamper_receipt'):receipt['binary']['sha256']='0'*64
 if control.get('legacy_runtime'):receipt['features']=[]
 if control.get('missing_replay'):receipt['features']=['direct-h-shifter-v1']
 if control.get('missing_manual_clutch'):receipt['features']=['direct-h-shifter-v1','direct-h-shifter-replay-v1']
 if control.get('missing_clutch_v3'):receipt['features']=['direct-h-shifter-v1','direct-h-shifter-replay-v1','manual-clutch-v1']
 if control.get('missing_awd'):receipt['features']=['direct-h-shifter-v1','direct-h-shifter-replay-v1','manual-clutch-v1','manual-clutch-replay-v3']
 if control.get('missing_center'):receipt['features']=['direct-h-shifter-v1','direct-h-shifter-replay-v1','manual-clutch-v1','manual-clutch-replay-v3','manual-clutch-awd-v1','manual-clutch-replay-v4']
 if control.get('missing_transfer'):receipt['features']=['direct-h-shifter-v1','direct-h-shifter-replay-v1','manual-clutch-v1','manual-clutch-replay-v3','manual-clutch-awd-v1','manual-clutch-replay-v4','manual-clutch-center-v1','manual-clutch-replay-v5']
 (work/'artifacts/fixed/build-receipt.json').write_text(json.dumps(receipt))
'''


def all_good(*_args, **_kwargs):
    return {"ok": True, "errors": [], "warnings": []}


class RuntimePreparationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="gt4 launcher test ")
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name)
        self.resources = self.folder / "recipe with spaces"
        (self.resources / "scripts").mkdir(parents=True)
        self.lock = {"schema_version": 1, "gt4": {"revision": "fixture-gt4"},
                     "sdl": {"revision": "fixture-sdl", "patches": [], "final_sources": {}},
                     "sdk": {"image": "fixture-sdk"}}
        (self.resources / "sources.lock.json").write_text(json.dumps(self.lock))
        (self.resources / "control.json").write_text("{}")
        for name in ("setup.py", "build_sdl.py", "build.py"):
            (self.resources / "scripts" / name).write_text(FAKE_STAGE)
        self.iso = self.folder / "own fixture.iso"
        self.iso.write_bytes(b"fixture original image")
        self.data = self.folder / "native launcher data"
        (self.data / "games/gt4/Saves").mkdir(parents=True)
        self.saved = self.data / "games/gt4/Saves/personal-save"
        self.saved.write_bytes(b"keep this native save")
        self.events = []

    def builder(self):
        return helper.RuntimeBuilder(self.iso, self.data, root=self.resources, checker=all_good,
                                     emit=self.events.append, source_verifier=lambda _work: None)

    def cache(self):
        return json.loads((self.data / "tuning-build/active-runtime.json").read_text())

    def calls(self, game):
        work = game.parent / "work"
        return [json.loads(line) for line in (work / "calls.jsonl").read_text().splitlines()]

    def test_three_stages_return_verified_runtime_without_native_profile_changes(self):
        game = self.builder().build()
        self.assertEqual([item["stage"] for item in self.calls(game)], ["setup.py", "build_sdl.py", "build.py"])
        self.assertEqual(len(self.cache()["files"]), 13)
        self.assertEqual(self.cache()["game_dir"], str(game))
        self.assertEqual({p.name for p in (game / "shaders").iterdir()}, helper.SHADERS)
        self.assertEqual((game / "lib/libSDL3.so.0").read_bytes(), b"fixture SDL runtime")
        self.assertEqual((game / "lib/SDL3-LICENSE.txt").read_bytes(), b"fixture SDL license")
        self.assertIn("direct-h-shifter-v1", json.loads((game / "tunning-runtime.json").read_text())["features"])
        self.assertIn("direct-h-shifter-replay-v1", json.loads((game / "tunning-runtime.json").read_text())["features"])
        self.assertIn("manual-clutch-v1", json.loads((game / "tunning-runtime.json").read_text())["features"])
        self.assertIn("manual-clutch-replay-v3", json.loads((game / "tunning-runtime.json").read_text())["features"])
        self.assertEqual(self.saved.read_bytes(), b"keep this native save")
        self.assertEqual([item["step"] for item in self.events if item["event"] == "step"], [1, 2, 3])
        self.assertEqual(self.events[-1], {"event": "done", "game_dir": str(game), "cached": False})
        self.assertFalse((self.data / "current.json").exists())
        self.assertFalse((self.data / "profiles").exists())

    def test_valid_cache_avoids_build_prerequisites_and_pipeline(self):
        game = self.builder().build()
        calls = self.calls(game)
        builder = self.builder()
        builder.checker = lambda *_: self.fail("A valid runtime cache should not require a compiler setup")
        self.assertEqual(builder.build(), game)
        self.assertEqual(self.calls(game), calls)
        self.assertTrue(self.events[-1]["cached"])

    def test_failed_attempt_can_retry_without_deleting_partial_outputs(self):
        (self.resources / "control.json").write_text(json.dumps({"fail": "build.py"}))
        with self.assertRaises(helper.BuildError):
            self.builder().build()
        attempts = self.data / "tuning-build/attempts"
        first = next(attempts.iterdir())
        self.assertTrue((first / "work/partial-output").is_file())
        self.assertFalse((self.data / "tuning-build/active-runtime.json").exists())
        (self.resources / "control.json").write_text("{}")
        game = self.builder().build()
        self.assertNotEqual(game.parent, first)
        self.assertEqual(len(list(attempts.iterdir())), 2)
        self.assertTrue((first / "work/partial-output").is_file())
        self.assertEqual(self.saved.read_bytes(), b"keep this native save")

    def test_tampered_runtime_is_not_reused_and_failed_replacement_preserves_cache(self):
        game = self.builder().build()
        cache_path = self.data / "tuning-build/active-runtime.json"
        previous = cache_path.read_bytes()
        original = (game / "gt4").read_bytes()
        altered = bytes([original[0] ^ 1]) + original[1:]
        (game / "gt4").write_bytes(altered)
        (self.resources / "control.json").write_text(json.dumps({"fail": "build.py"}))
        with self.assertRaises(helper.BuildError):
            self.builder().build()
        self.assertEqual(cache_path.read_bytes(), previous)
        self.assertEqual((game / "gt4").read_bytes(), altered)
        self.assertEqual(self.saved.read_bytes(), b"keep this native save")

    def test_changed_iso_same_metadata_does_not_reuse_old_runtime(self):
        first = self.builder().build()
        previous = self.iso.stat()
        content = self.iso.read_bytes()
        self.iso.write_bytes(bytes([content[0] ^ 1]) + content[1:])
        os.utime(self.iso, ns=(previous.st_atime_ns, previous.st_mtime_ns))
        second = self.builder().build()
        self.assertNotEqual(first, second)
        self.assertNotEqual((first / "gt4").read_bytes(), (second / "gt4").read_bytes())

    def test_bad_build_receipt_never_becomes_active(self):
        (self.resources / "control.json").write_text(json.dumps({"tamper_receipt": True}))
        with self.assertRaises(helper.BuildError):
            self.builder().build()
        self.assertFalse((self.data / "tuning-build/active-runtime.json").exists())

    def test_runtime_without_h_replay_support_never_becomes_active(self):
        (self.resources / "control.json").write_text(json.dumps({"missing_replay": True}))
        with self.assertRaises(helper.BuildError):
            self.builder().build()
        self.assertFalse((self.data / "tuning-build/active-runtime.json").exists())

    def test_runtime_without_manual_clutch_never_becomes_active(self):
        (self.resources / "control.json").write_text(json.dumps({"missing_manual_clutch": True}))
        with self.assertRaises(helper.BuildError):
            self.builder().build()
        self.assertFalse((self.data / "tuning-build/active-runtime.json").exists())

    def test_runtime_without_awd_replay_support_never_becomes_active(self):
        (self.resources / "control.json").write_text(json.dumps({"missing_awd": True}))
        with self.assertRaises(helper.BuildError):
            self.builder().build()
        self.assertFalse((self.data / "tuning-build/active-runtime.json").exists())

    def test_runtime_without_center_clutch_support_never_becomes_active(self):
        (self.resources / "control.json").write_text(json.dumps({"missing_center": True}))
        with self.assertRaises(helper.BuildError):
            self.builder().build()
        self.assertFalse((self.data / "tuning-build/active-runtime.json").exists())

    def test_runtime_without_transfer_clutch_support_never_becomes_active(self):
        (self.resources / "control.json").write_text(json.dumps({"missing_transfer": True}))
        with self.assertRaises(helper.BuildError):
            self.builder().build()
        self.assertFalse((self.data / "tuning-build/active-runtime.json").exists())

    def test_hash_only_license_receipt_rejects_an_altered_license(self):
        (self.resources / "control.json").write_text(json.dumps({"tamper_license": True}))
        with self.assertRaisesRegex(helper.BuildError, "licencia SDL"):
            self.builder().build()
        self.assertFalse((self.data / "tuning-build/active-runtime.json").exists())

    def test_runtime_without_current_clutch_policy_never_becomes_active(self):
        (self.resources / "control.json").write_text(json.dumps({"missing_clutch_v3": True}))
        with self.assertRaises(helper.BuildError):
            self.builder().build()
        self.assertFalse((self.data / "tuning-build/active-runtime.json").exists())

    def test_old_runtime_cannot_be_activated_for_the_new_wheel_launcher(self):
        (self.resources / "control.json").write_text(json.dumps({"legacy_runtime": True}))
        with self.assertRaises(helper.BuildError):
            self.builder().build()
        self.assertFalse((self.data / "tuning-build/active-runtime.json").exists())

    def test_malformed_cache_does_not_claim_a_ready_runtime(self):
        base = self.data / "tuning-build"
        base.mkdir()
        (base / "active-runtime.json").write_text("null")
        game = self.builder().build()
        self.assertTrue((game / "gt4").is_file())
        self.assertFalse(self.events[-1]["cached"])


class NativeContractTests(unittest.TestCase):
    def test_container_tools_restore_host_xdg_without_changing_game_environment(self):
        restored = {"XDG_DATA_HOME": "/fixture/host-data", "XDG_CONFIG_HOME": None, "XDG_CACHE_HOME": "/fixture/host-cache"}
        with patch.dict(os.environ, {"XDG_DATA_HOME": "/fixture/game-profile", "XDG_CONFIG_HOME": "/fixture/game-config",
                                     "GT4_TUNING_HOST_XDG": json.dumps(restored)}):
            result = helper.tool_environment()
            self.assertEqual(result["XDG_DATA_HOME"], "/fixture/host-data")
            self.assertNotIn("XDG_CONFIG_HOME", result)
            self.assertEqual(result["XDG_CACHE_HOME"], "/fixture/host-cache")
            self.assertEqual(os.environ["XDG_DATA_HOME"], "/fixture/game-profile")

    def test_accepts_the_exact_native_launcher_arguments(self):
        arguments = ["launcher_build.py", "--iso", "/fixture/own.iso", "--data-root", "/fixture/data",
                     "--cancel-on-eof", "--preflight"]
        output = io.StringIO()
        with patch.object(sys, "argv", arguments), patch.object(helper, "preflight", return_value={"ok": True, "errors": [], "warnings": []}), contextlib.redirect_stdout(output):
            self.assertEqual(helper.main(), 0)
        self.assertTrue(json.loads(output.getvalue())["ok"])


class CancellationTests(unittest.TestCase):
    def test_cancel_line_sets_flag_without_buffered_stdin(self):
        source, target = os.pipe()
        finished, cancelled = threading.Event(), threading.Event()
        reader = threading.Thread(target=helper.listen_for_cancel, args=(source, cancelled, finished))
        reader.start()
        try:
            os.write(target, b"ignored\ncan")
            self.assertFalse(cancelled.wait(0.05))
            os.write(target, b"cel\n")
            self.assertTrue(cancelled.wait(2))
        finally:
            finished.set()
            reader.join(timeout=1)
            os.close(source)
            os.close(target)

    @unittest.skipUnless(os.name == "posix", "Owned process-group cancellation is POSIX-only")
    def test_eof_cancels_only_when_requested_by_native_launcher(self):
        for enabled in (False, True):
            source, target = os.pipe()
            os.close(target)
            finished, cancelled = threading.Event(), threading.Event()
            try:
                helper.listen_for_cancel(source, cancelled, finished, enabled)
                self.assertEqual(cancelled.is_set(), enabled)
            finally:
                os.close(source)

    @unittest.skipUnless(os.name == "posix", "Owned process-group cancellation is POSIX-only")
    def test_cancel_stops_command_and_its_child_without_killing_caller(self):
        with tempfile.TemporaryDirectory(prefix="gt4 cancel test ") as folder:
            root = Path(folder)
            pidfile = root / "processes.json"
            script = root / "job.py"
            script.write_text(
                "import json,os,pathlib,subprocess,sys,time\n"
                "child=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)'])\n"
                "pathlib.Path(sys.argv[1]).write_text(json.dumps([os.getpid(),child.pid]))\n"
                "print('ready',flush=True)\n"
                "time.sleep(60)\n")
            builder = helper.RuntimeBuilder(root / "unused.iso", root / "data", root=root, emit=lambda _: None)
            errors = []

            def run():
                try:
                    builder.command([sys.executable, script, pidfile], os.environ.copy())
                except BaseException as error:
                    errors.append(error)

            thread = threading.Thread(target=run)
            thread.start()
            deadline = time.monotonic() + 5
            while not pidfile.exists() and time.monotonic() < deadline:
                time.sleep(0.02)
            try:
                self.assertTrue(pidfile.exists())
                pids = json.loads(pidfile.read_text())
                self.assertNotEqual(pids[0], os.getpgrp())
                builder.request_cancel()
                thread.join(timeout=8)
                self.assertFalse(thread.is_alive())
                self.assertTrue(any(isinstance(error, helper.BuildCancelled) for error in errors))
                for pid in pids:
                    stat = Path(f"/proc/{pid}/stat")
                    self.assertTrue(not stat.exists() or stat.read_text().split()[2] == "Z")
            finally:
                builder.request_cancel()
                builder.stop_command()
                thread.join(timeout=8)


if __name__ == "__main__":
    unittest.main()
