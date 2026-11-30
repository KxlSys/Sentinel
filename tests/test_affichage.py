"""Tests de src/affichage.py (couche de présentation, sans print ni input)."""

from __future__ import annotations

import io
import unittest

from tests._helpers import ROOT  # noqa: F401  (ajoute la racine au chemin d'import)
from src.affichage import banner, color_supported, format_status, format_table, style
from src.models import ServiceStatus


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


if __name__ == "__main__":
    unittest.main()
