#!/usr/bin/env python3
"""Tests du lecteur sûr de catalogue de validations CI-03."""
import copy
import importlib.util
import json
import os
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(__file__)), "tools", "validation_catalog.py")
SPEC = importlib.util.spec_from_file_location("validation_catalog", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ValidationCatalogTests(unittest.TestCase):
    def setUp(self):
        self.valid = {
            "schema_version": 1,
            "project": "Fixture",
            "checks": [{
                "id": "unit-tests",
                "name": "Unit tests",
                "description": "Run the project's unit test suite.",
                "category": "tests",
                "level": "pr_full",
                "gate": "blocking",
                "required": True,
                "platforms": ["linux"],
                "execution": {
                    "mode": "github_actions",
                    "workflow_file": ".github/workflows/ci.yml",
                    "job_name": "Unit tests"
                }
            }, {
                "id": "hardware-check",
                "name": "Real device check",
                "description": "Validate on physical hardware.",
                "category": "compatibility",
                "level": "compatibility",
                "gate": "manual",
                "required": True,
                "platforms": ["android"],
                "execution": {"mode": "manual"}
            }]
        }

    def test_valid_catalog(self):
        self.assertEqual([], MODULE.validate_catalog(self.valid))

    def test_duplicate_ids_rejected(self):
        data = copy.deepcopy(self.valid)
        data["checks"].append(copy.deepcopy(data["checks"][0]))
        self.assertTrue(any("dupliqué" in error for error in MODULE.validate_catalog(data)))

    def test_unknown_executable_fields_rejected(self):
        data = copy.deepcopy(self.valid)
        data["checks"][0]["command"] = "touch /tmp/pwned"
        self.assertTrue(any("propriétés inconnues" in error for error in MODULE.validate_catalog(data)))

    def test_execution_payload_rejected(self):
        data = copy.deepcopy(self.valid)
        data["checks"][0]["execution"]["args"] = ["--danger"]
        self.assertTrue(any("execution inconnues" in error for error in MODULE.validate_catalog(data)))

    def test_malformed_field_types_are_rejected_without_crashing(self):
        data = copy.deepcopy(self.valid)
        data["checks"][0]["category"] = []
        data["checks"][0]["level"] = {}
        data["checks"][0]["gate"] = []
        data["checks"][0]["platforms"] = [[], "linux"]
        self.assertTrue(MODULE.validate_catalog(data))

    def test_workflow_path_traversal_rejected(self):
        data = copy.deepcopy(self.valid)
        data["checks"][0]["execution"]["workflow_file"] = ".github/workflows/../../outside.yml"
        self.assertTrue(any("workflow invalide" in error for error in MODULE.validate_catalog(data)))

    def test_manual_check_must_have_manual_gate(self):
        data = copy.deepcopy(self.valid)
        data["checks"][1]["gate"] = "blocking"
        self.assertTrue(any("gate=manual" in error for error in MODULE.validate_catalog(data)))

    def test_github_actions_check_cannot_be_manual_gate(self):
        data = copy.deepcopy(self.valid)
        data["checks"][0]["gate"] = "manual"
        self.assertTrue(any("blocking ou advisory" in error for error in MODULE.validate_catalog(data)))

    def test_duplicate_platforms_rejected(self):
        data = copy.deepcopy(self.valid)
        data["checks"][0]["platforms"] = ["linux", "linux"]
        self.assertTrue(any("plateformes invalides" in error for error in MODULE.validate_catalog(data)))

    def test_missing_catalog_is_optional(self):
        with tempfile.TemporaryDirectory() as root:
            catalog, errors, path = MODULE.load_catalog(root)
            self.assertIsNone(catalog)
            self.assertEqual([], errors)
            self.assertFalse(os.path.exists(path))

    def test_catalog_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as outside:
            target = os.path.join(outside, "catalog.json")
            with open(target, "w", encoding="utf-8") as handle:
                json.dump(self.valid, handle)
            link = os.path.join(root, MODULE.CATALOG_NAME)
            try:
                os.symlink(target, link)
            except (OSError, NotImplementedError):
                self.skipTest("Création de lien symbolique non autorisée")
            catalog, errors, unused = MODULE.load_catalog(root)
            self.assertIsNone(catalog)
            self.assertTrue(any("lien symbolique" in error for error in errors))

    def test_catalog_load_and_display_never_claims_success(self):
        with tempfile.TemporaryDirectory() as root:
            with open(os.path.join(root, MODULE.CATALOG_NAME), "w", encoding="utf-8") as handle:
                json.dump(self.valid, handle)
            catalog, errors, unused = MODULE.load_catalog(root)
            self.assertEqual([], errors)
            self.assertIsNotNone(catalog)
            # Force les deux contrôles dans le périmètre de la plateforme du test.
            catalog["checks"][0]["platforms"] = ["all"]
            catalog["checks"][1]["platforms"] = ["all"]
            # La fonction d'affichage n'émet que des états de preuve manquante/manuelle.
            from io import StringIO
            import contextlib
            output = StringIO()
            with contextlib.redirect_stdout(output):
                MODULE.display_catalog(catalog, "linux")
            self.assertIn("PREUVE NON COLLECTÉE", output.getvalue())
            self.assertIn("MANUAL REQUIRED", output.getvalue())
            self.assertNotIn("PASSED", output.getvalue())
            self.assertNotIn("SUCCESS", output.getvalue())


if __name__ == "__main__":
    unittest.main()
