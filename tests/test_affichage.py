"""Tests de src/affichage.py (couche de présentation, sans print ni input)."""

from __future__ import annotations

import io
import unittest

from tests._helpers import ROOT  # noqa: F401  (ajoute la racine au chemin d'import)
from src.affichage import (banner, big_text, color_supported, format_anomalies, format_severity, format_status,
                           format_table, key_values, style, success, visible_length)
from src.models import Anomaly, ServiceStatus, Severity


class FakeTty(io.StringIO):
    def isatty(self) -> bool:
        return True


class TableTest(unittest.TestCase):
    def test_columns_are_aligned(self):
        table = format_table(["machine", "port"], [["srv-web-01", 80], ["db", 5432]])
        self.assertEqual(
            table.splitlines(),
            ["machine     port", "----------  ----", "srv-web-01  80", "db          5432"],
        )

    def test_empty_table_shows_message(self):
        table = format_table(["machine"], [])
        self.assertEqual(table.splitlines()[-1], "(aucune donnée)")

    def test_wrong_column_count_is_rejected(self):
        with self.assertRaises(ValueError):
            format_table(["a", "b"], [["seulement-une"]])


class ColorTest(unittest.TestCase):
    def test_style_without_color_returns_plain_text(self):
        self.assertEqual(style("UP", "green", enabled=False), "UP")

    def test_style_with_color_wraps_text(self):
        self.assertEqual(style("UP", "green", enabled=True), "\033[32mUP\033[0m")

    def test_status_text_stays_readable(self):
        for status in ServiceStatus:
            self.assertEqual(format_status(status, color=False), status.value)
            self.assertIn(status.value, format_status(status, color=True))

    def test_no_color_for_redirected_output(self):
        self.assertFalse(color_supported(io.StringIO(), environ={}))

    def test_no_color_when_no_color_variable_is_set(self):
        self.assertFalse(color_supported(FakeTty(), environ={"NO_COLOR": "1", "WT_SESSION": "x"}))

    def test_banner_contains_title_and_version(self):
        text = banner("ASSR Sentinel", "1.2.3")
        self.assertIn("ASSR SENTINEL", text)
        self.assertIn("v1.2.3", text)
        self.assertNotIn("\033[", text)


class PresentationTest(unittest.TestCase):
    def test_big_text_has_five_aligned_rows(self):
        rows = big_text("sentinel")
        self.assertEqual(len(rows), 5)
        self.assertTrue(rows[0].startswith(" ####"))

    def test_banner_shows_simulation_mode(self):
        self.assertIn("MODE SIMULATION", banner("ASSR Sentinel", "1.0"))

    def test_error_status_is_orange_and_critical_is_bold_red(self):
        self.assertEqual(format_status(ServiceStatus.ERROR, color=True), "\033[38;5;208mERROR\033[0m")
        self.assertEqual(format_severity(Severity.CRITICAL, color=True), "\033[1;31mCRITICAL\033[0m")
        self.assertEqual(format_severity(Severity.HIGH, color=False), "HIGH")

    def test_success_and_key_values(self):
        self.assertEqual(success("3 rapports exportés"), "[OK] 3 rapports exportés")
        self.assertEqual(key_values([("UP", 4), ("ERROR", 1)]).splitlines(), ["  UP    : 4", "  ERROR : 1"])

    def test_colored_cells_stay_aligned(self):
        table = format_table(["S", "x"], [[format_status(ServiceStatus.UP, True), "a"],
                                          [format_status(ServiceStatus.ERROR, True), "b"]], color=True)
        rows = table.splitlines()[2:]
        self.assertEqual(visible_length(rows[0]), visible_length(rows[1]))

    def test_force_color_variable(self):
        self.assertTrue(color_supported(io.StringIO(), environ={"FORCE_COLOR": "1"}))
        self.assertFalse(color_supported(io.StringIO(), environ={"FORCE_COLOR": "1", "NO_COLOR": "1"}))


class AnomalySummaryTest(unittest.TestCase):
    """INT-20 : affichage limité, comptes toujours affichés."""

    @staticmethod
    def anomalies(count: int) -> list[Anomaly]:
        return [Anomaly("data/inventory.json", f"machine #{i}", "adresse IPv4 invalide", "INVALID_IP") for i in range(1, count + 1)]

    def test_over_limit_shows_counts_and_remaining(self):
        lines = format_anomalies(self.anomalies(25), limit=20).splitlines()
        self.assertEqual(lines[0], "Anomalies : 25 au total, 20 affichée(s), 5 non affichée(s)")
        self.assertEqual(len([line for line in lines if line.startswith("  - ")]), 20)
        self.assertIn("5 anomalie(s) supplémentaire(s)", lines[-1])
        self.assertIn("[INVALID_IP] data/inventory.json, machine #1 : adresse IPv4 invalide", lines[1])

    def test_under_limit_shows_everything(self):
        text = format_anomalies(self.anomalies(3), limit=20)
        self.assertTrue(text.startswith("Anomalies : 3 au total, 3 affichée(s), 0 non affichée(s)"))
        self.assertNotIn("supplémentaire", text)

    def test_no_anomaly(self):
        self.assertEqual(format_anomalies([], limit=20), "Anomalies : 0 au total, 0 affichée(s), 0 non affichée(s)")

    def test_limit_zero_shows_only_counts(self):
        lines = format_anomalies(self.anomalies(2), limit=0).splitlines()
        self.assertEqual(lines[0], "Anomalies : 2 au total, 0 affichée(s), 2 non affichée(s)")
        self.assertFalse(any(line.startswith("  - ") for line in lines))

    def test_negative_limit_rejected(self):
        with self.assertRaises(ValueError):
            format_anomalies([], limit=-1)


if __name__ == "__main__":
    unittest.main()
