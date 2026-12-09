import importlib.util
import json
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("storage_report", Path(__file__).resolve().parents[1] / "tools/storage_report.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class StorageReportTest(unittest.TestCase):
    def report(self):
        return {
            "schema_version": 1, "instance": "demo", "filesystem": "exfat",
            "host_free_bytes": 1073741824,
            "mount_points": [{"name": "var", "state": "directory"}, {"name": "vendor", "state": "missing"}],
            "host_var_contains_data": False, "exfat_virtiofs_risk": True,
            "volumes": {f"demo-{suffix}": "absent" for suffix in ("app-var", "app-vendor", "db-donnees")},
            "write_probe": "not_run", "recommendation": "native_storage_candidate",
        }

    def test_valid_report(self):
        output = MODULE.render(MODULE.parse_report(json.dumps(self.report())))
        self.assertIn("1.00 Gio", output)
        self.assertIn("Sonde d'écriture : non exécutée", output)
        self.assertIn("ni compatibilité ni disponibilité", output)

    def test_unknown_remains_unknown(self):
        report = self.report()
        report.update(filesystem=None, host_free_bytes=None, exfat_virtiofs_risk=None, recommendation="manual_review")
        self.assertIn("Système de fichiers : non vérifié", MODULE.render(MODULE.parse_report(json.dumps(report))))

    def test_active_probe_states(self):
        for state, label in [("passed", "réussie selon le rapport"), ("failed", "échec signalé"), ("unavailable", "indisponible")]:
            report = self.report()
            report["write_probe"] = state
            self.assertIn(label, MODULE.render(MODULE.parse_report(json.dumps(report))))

    def test_native_probe_backward_compatibility(self):
        output = MODULE.render(MODULE.parse_report(json.dumps(self.report())))
        self.assertIn("Sonde de persistance native : non exécutée", output)

    def test_native_probe_valid_states(self):
        for probe, cleanup in (("passed", "passed"), ("failed", "passed"),
                               ("failed", "failed"), ("failed", "not_needed"),
                               ("unavailable", "not_needed")):
            with self.subTest(probe=probe, cleanup=cleanup):
                report = self.report()
                report.update(native_volume_probe=probe, native_volume_cleanup=cleanup)
                if cleanup == "failed":
                    report["native_volume_residual"] = "blb-storage-probe-" + "a" * 32
                output = MODULE.render(MODULE.parse_report(json.dumps(report)))
                self.assertIn("Sonde de persistance native :", output)
                self.assertIn("Nettoyage de la sonde native :", output)
                if cleanup == "failed":
                    self.assertIn(report["native_volume_residual"], output)
                    self.assertIn("Aucune suppression automatique", output)

    def test_native_probe_rejects_inconsistent_or_unsafe_fields(self):
        for fields in (
            {"native_volume_probe": "passed"},
            {"native_volume_cleanup": "passed"},
            {"native_volume_probe": "passed", "native_volume_cleanup": "failed"},
            {"native_volume_probe": "failed", "native_volume_cleanup": "failed"},
            {"native_volume_probe": "failed", "native_volume_cleanup": "failed", "native_volume_residual": "demo-db-donnees"},
            {"native_volume_probe": "failed", "native_volume_cleanup": "failed", "native_volume_residual": "bad\nname"},
            {"native_volume_probe": "passed", "native_volume_cleanup": "passed", "native_volume_residual": "blb-storage-probe-" + "a" * 32},
            {"native_volume_probe": "unavailable", "native_volume_cleanup": "passed"},
            {"native_volume_probe": ["passed"], "native_volume_cleanup": "passed"},
        ):
            with self.subTest(fields=fields):
                report = self.report()
                report.update(fields)
                with self.assertRaises(ValueError):
                    MODULE.parse_report(json.dumps(report))

    def test_invalid_reports(self):
        for key, value in [("schema_version", 2), ("instance", "\\x1b[31m"), ("filesystem", "bad\nname"),
                           ("host_free_bytes", -1), ("mount_points", []), ("volumes", {}),
                           ("write_probe", "arbitrary"), ("recommendation", "run command")]:
            with self.subTest(key=key):
                report = self.report()
                report[key] = value
                with self.assertRaises(ValueError):
                    MODULE.parse_report(json.dumps(report))


if __name__ == "__main__":
    unittest.main()
