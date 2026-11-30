"""Tests de src/config.py (implémenté en Phase 0).

Couvre : configuration valide, fichier introuvable, JSON invalide, clés
manquantes, types incorrects, bornes des seuils/délais, fuseaux, résolution
des chemins relatifs, modification des seuils sans changer le code.
"""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from datetime import timedelta, timezone
from pathlib import Path

from tests._helpers import ROOT
from src.config import load_config, parse_config, parse_timezone
from src.exceptions import ConfigError
from src.models import Severity

VALID = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def _with(path: list[str], value: object) -> dict:
    """Copie de la configuration valide avec une valeur remplacée (ou supprimée si value is _DELETE)."""
    data = copy.deepcopy(VALID)
    node = data
    for key in path[:-1]:
        node = node[key]
    if value is _DELETE:
        del node[path[-1]]
    else:
        node[path[-1]] = value
    return data


_DELETE = object()


class LoadConfigFileTest(unittest.TestCase):
    def test_repository_config_is_valid(self):
        config = load_config(ROOT / "config.json")
        self.assertEqual(config.supervision_mode, "simulation")
        self.assertEqual(config.r1.failure_threshold, 5)
        self.assertEqual(config.r1.window_minutes, 10)
        self.assertEqual(config.r2.severity, Severity.CRITICAL)
        self.assertEqual(config.default_timezone, timezone.utc)
        self.assertEqual(config.inventory_path, (ROOT / "data" / "inventory.json").resolve())

    def test_missing_file_raises_config_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ConfigError) as ctx:
                load_config(Path(tmp) / "absent.json")
        self.assertIn("introuvable", str(ctx.exception))

    def test_invalid_json_reports_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text('{"inventory": {"path": "x.json",}}', encoding="utf-8")
            with self.assertRaises(ConfigError) as ctx:
                load_config(path)
        self.assertIn("JSON invalide", str(ctx.exception))
        self.assertIn("ligne 1", str(ctx.exception))

    def test_relative_paths_resolved_from_config_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            sub = Path(tmp) / "conf"
            sub.mkdir()
            path = sub / "config.json"
            path.write_text(json.dumps(VALID), encoding="utf-8")
            config = load_config(path)
        self.assertEqual(config.inventory_path, (sub / "data" / "inventory.json").resolve())
        self.assertEqual(config.reports_dir, (sub / "out").resolve())

    def test_file_with_utf8_bom_is_accepted(self):
        """Non-régression ANO-P0-002 : fichier enregistré avec BOM (Bloc-notes, PowerShell 5)."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_bytes(b"\xef\xbb\xbf" + json.dumps(VALID).encode("utf-8"))
            config = load_config(path)
        self.assertEqual(config.r1.failure_threshold, 5)

    def test_changed_threshold_is_taken_into_account(self):
        """Cahier des charges §11 : changer le seuil dans le JSON sans modifier le code."""
        config = parse_config(_with(["detection", "r1", "failure_threshold"], 3), base_dir=ROOT)
        self.assertEqual(config.r1.failure_threshold, 3)


class ConfigValidationTest(unittest.TestCase):
    def assert_rejected(self, path: list[str], value: object, expected_key: str) -> None:
        with self.assertRaises(ConfigError) as ctx:
            parse_config(_with(path, value), base_dir=ROOT)
        self.assertIn(expected_key, str(ctx.exception))

    def test_root_must_be_object(self):
        with self.assertRaises(ConfigError):
            parse_config([1, 2, 3], base_dir=ROOT)

    def test_missing_section(self):
        self.assert_rejected(["detection"], _DELETE, "detection")

    def test_missing_rule_key(self):
        self.assert_rejected(["detection", "r2", "window_minutes"], _DELETE, "detection.r2.window_minutes")

    def test_threshold_wrong_type(self):
        self.assert_rejected(["detection", "r1", "failure_threshold"], "cinq", "detection.r1.failure_threshold")

    def test_threshold_boolean_rejected(self):
        # En Python, True est un int : il doit quand même être refusé.
        self.assert_rejected(["detection", "r1", "failure_threshold"], True, "detection.r1.failure_threshold")

    def test_threshold_zero_rejected(self):
        self.assert_rejected(["detection", "r1", "failure_threshold"], 0, "hors limites")

    def test_window_negative_rejected(self):
        self.assert_rejected(["detection", "r2", "window_minutes"], -10, "hors limites")

    def test_timeout_zero_rejected(self):
        self.assert_rejected(["supervision", "default_timeout_seconds"], 0, "supervision.default_timeout_seconds")

    def test_unknown_supervision_mode_rejected(self):
        self.assert_rejected(["supervision", "mode"], "scan", "supervision.mode")

    def test_unknown_severity_rejected(self):
        self.assert_rejected(["detection", "r1", "severity"], "URGENT", "detection.r1.severity")

    def test_empty_log_paths_rejected(self):
        self.assert_rejected(["logs", "paths"], [], "logs.paths")

    def test_enabled_must_be_boolean(self):
        self.assert_rejected(["detection", "r1", "enabled"], "oui", "detection.r1.enabled")

    def test_default_year_is_optional(self):
        config = parse_config(_with(["logs", "default_year"], _DELETE), base_dir=ROOT)
        self.assertIsNone(config.default_year)

    def test_path_with_control_character_rejected(self):
        """Non-régression ANO-P0-003 : un caractère NUL faisait planter l'ouverture plus tard."""
        self.assert_rejected(["inventory", "path"], "data/inv\x00.json", "inventory.path")

    def test_nan_timeout_rejected(self):
        self.assert_rejected(["supervision", "default_timeout_seconds"], float("nan"), "hors limites")


class DisplayConfigTest(unittest.TestCase):
    """INT-20 : nombre d'anomalies détaillées en console, configurable."""

    def test_repository_value(self):
        self.assertEqual(load_config(ROOT / "config.json").max_console_anomalies, 20)

    def test_section_is_optional_with_default_20(self):
        config = parse_config(_with(["display"], _DELETE), base_dir=ROOT)
        self.assertEqual(config.max_console_anomalies, 20)

    def test_custom_value_and_zero_accepted(self):
        for value in (0, 5, 500):
            with self.subTest(value=value):
                config = parse_config(_with(["display", "max_anomalies"], value), base_dir=ROOT)
                self.assertEqual(config.max_console_anomalies, value)

    def test_invalid_values_rejected(self):
        for value in (-1, True, "20", 2.5):
            with self.subTest(value=value):
                with self.assertRaises(ConfigError) as ctx:
                    parse_config(_with(["display", "max_anomalies"], value), base_dir=ROOT)
                self.assertIn("display.max_anomalies", str(ctx.exception))


class TimezoneTest(unittest.TestCase):
    def test_utc_and_offsets(self):
        self.assertEqual(parse_timezone("UTC"), timezone.utc)
        self.assertEqual(parse_timezone("+01:00"), timezone(timedelta(hours=1)))
        self.assertEqual(parse_timezone("-05:30"), timezone(-timedelta(hours=5, minutes=30)))

    def test_offset_limits(self):
        """Non-régression ANO-P0-004 : les décalages réels vont de -12:00 à +14:00."""
        self.assertEqual(parse_timezone("+14:00"), timezone(timedelta(hours=14)))
        for value in ("+14:30", "+15:00", "+01:60"):
            with self.subTest(value=value):
                with self.assertRaises(ConfigError):
                    parse_timezone(value)

    def test_iana_name_rejected_with_explanation(self):
        with self.assertRaises(ConfigError) as ctx:
            parse_timezone("Europe/Paris")
        self.assertIn("UTC", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
