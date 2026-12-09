import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import collect_storage as C


class CollectorTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.provider = self.root / "tools/apple_container_provider.py"
        self.provider.parent.mkdir()
        self.provider.write_bytes(b"approved snapshot")
        self.addCleanup(patch.stopall)
        patch.object(C, "PROVIDER_SHA256", hashlib.sha256(b"approved snapshot").hexdigest()).start()

    def report(self):
        return {
            "schema_version": 1, "instance": "demo", "filesystem": "exfat",
            "host_free_bytes": 1000, "mount_points": [
                {"name": "var", "state": "directory"}, {"name": "vendor", "state": "missing"}],
            "host_var_contains_data": False, "exfat_virtiofs_risk": True,
            "volumes": {f"demo-{s}": "absent" for s in ("app-var", "app-vendor", "db-donnees")},
            "write_probe": "not_run", "recommendation": "manual_review",
        }

    def test_verified_snapshot_and_fixed_arguments(self):
        def run(args, **kwargs):
            self.assertEqual(args[:2], [sys.executable, "-I"])
            self.assertNotEqual(Path(args[2]), self.provider)
            self.assertEqual(Path(args[2]).read_bytes(), b"approved snapshot")
            self.assertEqual(args[3:], ["storage", "--root", str(self.root.resolve()), "--instance", "demo"])
            self.assertEqual(kwargs["timeout"], 900)
            self.assertEqual(kwargs["stdin"], subprocess.DEVNULL)
            return subprocess.CompletedProcess(args, 0, json.dumps(self.report()).encode(), b"secret")
        with patch.object(C.subprocess, "run", side_effect=run):
            report, code = C.collect(self.root, "demo", "storage")
        self.assertEqual(code, 0)
        self.assertEqual(report["instance"], "demo")

    def test_refuses_modified_provider_and_unconfirmed_active(self):
        with patch.object(C.subprocess, "run") as run:
            with self.assertRaises(ValueError):
                C.collect(self.root, "demo", "storage-probe")
            self.provider.write_bytes(b"modified")
            with self.assertRaises(ValueError):
                C.collect(self.root, "demo", "storage")
            run.assert_not_called()

    def test_refuses_unknown_action_and_instance(self):
        with patch.object(C.subprocess, "run") as run:
            for a, i in [("start", "demo"), ("storage", "--flag"), ("storage", "x/y")]:
                with self.assertRaises(ValueError):
                    C.collect(self.root, i, a)
            run.assert_not_called()

    def test_failed_probe_is_saved_as_failure(self):
        report = self.report()
        report.update(native_volume_probe="failed", native_volume_cleanup="passed")
        with patch.object(C.subprocess, "run", return_value=subprocess.CompletedProcess([], 2, json.dumps(report).encode(), b"")):
            actual, rc = C.collect(self.root, "demo", "native-volume-probe", confirmed=True)
        self.assertEqual(rc, 2)
        actual["unknown_secret"] = "do not save"
        actual["mount_points"][0]["unknown_secret"] = "do not save"
        a = C.save_report(actual, self.root / "logs", "native-volume-probe")
        b = C.save_report(actual, self.root / "logs", "native-volume-probe")
        self.assertNotEqual(a, b)
        self.assertNotIn("unknown_secret", a.read_text())
        self.assertEqual(json.loads(a.read_text())["native_volume_probe"], "failed")

    def test_rejects_mismatched_results(self):
        report = self.report()
        for rc, payload in [(0, b"not-json"), (2, json.dumps(report).encode()), (0, json.dumps(dict(report, instance="other")).encode())]:
            with patch.object(C.subprocess, "run", return_value=subprocess.CompletedProcess([], rc, payload, b"")):
                with self.assertRaises(ValueError):
                    C.collect(self.root, "demo", "storage")


if __name__ == "__main__":
    unittest.main()
