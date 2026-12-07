#!/usr/bin/env python3
"""Tests unitaires du lecteur sûr de manifestes Blobora."""
import importlib.util, os, tempfile, unittest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(__file__)), "tools", "environment_manifest.py")
SPEC = importlib.util.spec_from_file_location("environment_manifest", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class EnvironmentManifestTests(unittest.TestCase):
    def setUp(self):
        self.valid = {
            "schema_version": 1, "project": "Fixture",
            "requirements": [{
                "id": "git", "name": "Git", "category": "cli", "purpose": "Tests",
                "scopes": ["development"], "required": True, "platforms": ["all"],
                "detection": {"type": "executable", "command": "git", "version_probe": "git.version"},
                "version": {"scheme": "numeric", "minimum": "2.0"}
            }]
        }

    def test_valid_manifest(self):
        self.assertEqual([], MODULE.validate_manifest(self.valid))

    def test_duplicate_ids_rejected(self):
        self.valid["requirements"].append(dict(self.valid["requirements"][0]))
        self.assertTrue(any("dupliqué" in error for error in MODULE.validate_manifest(self.valid)))

    def test_arbitrary_executable_command_rejected(self):
        self.valid["requirements"][0]["detection"]["command"] = "git; touch /tmp/pwned"
        self.assertTrue(MODULE.validate_manifest(self.valid))

    def test_parent_traversal_rejected(self):
        self.valid["requirements"][0]["detection"] = {"type": "project_file", "path": "../outside"}
        self.assertTrue(MODULE.validate_manifest(self.valid))

    def test_unknown_probe_never_executes_manifest_value(self):
        self.assertIsNone(MODULE.probe_version("touch /tmp/pwned"))

    def test_probe_must_match_registered_executable(self):
        self.assertIsNone(MODULE.probe_version("git.version", "node"))

    def test_numeric_version_constraints(self):
        constraint = {"scheme": "numeric", "minimum": "2.30"}
        self.assertTrue(MODULE.version_satisfies("2.43.1", constraint))
        self.assertTrue(MODULE.version_satisfies("2.30.0", constraint))
        self.assertFalse(MODULE.version_satisfies("2.29.9", constraint))

    def test_project_file_symlink_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as outside:
            outside_file = os.path.join(outside, "secret.txt")
            with open(outside_file, "w", encoding="utf-8") as handle:
                handle.write("secret")
            link = os.path.join(root, "linked.txt")
            try:
                os.symlink(outside_file, link)
            except (OSError, NotImplementedError):
                self.skipTest("Création de lien symbolique non autorisée")
            item = {"id": "config", "name": "Config", "required": True,
                "platforms": ["all"], "detection": {"type": "project_file", "path": "linked.txt"}}
            status, unused = MODULE.diagnose_requirement(item, root, "macos")
            self.assertEqual("REFUSÉ", status)


if __name__ == "__main__":
    unittest.main()
