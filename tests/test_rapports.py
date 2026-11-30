"""Tests de src/rapports.py (F5) — cas T29 et T30."""

from __future__ import annotations

import csv
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from tests._helpers import ROOT, assert_contract
from src import incidents as inc
from src import rapports, supervision
from src.inventory import load_inventory
from src.models import Alert, Anomaly, Severity

NOW = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
ALERT = Alert("R1-a", "R1", NOW, "203.0.113.45", Severity.HIGH, "6 échecs", ("e1",))


def demo_supervision():
    machines = load_inventory(ROOT / "data" / "inventory.json", 3.0).machines
    scenarios, _ = supervision.load_scenarios(ROOT / "data" / "scenarios.json")
    return supervision.run_simulation(machines, scenarios)


class ContractTest(unittest.TestCase):
    def test_public_functions_match_contract(self):
        assert_contract(self, rapports, {
            "export_supervision_csv": ["report", "path"],
            "export_alerts_incidents_json": ["alerts", "incidents", "path"],
            "build_text_summary": ["supervision", "log_result", "alerts", "incidents", "anomalies", "anomaly_limit"],
            "export_text_summary": ["summary", "path"],
        })


class ExportTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_t29_supervision_csv(self):
        path = rapports.export_supervision_csv(demo_supervision(), self.folder / "rapports" / "supervision.csv")
        with path.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 7)  # un service contrôlé par ligne
        self.assertEqual(rows[2]["statut"], "DOWN")

    def test_t30_json_report(self):
        incidents = []
        inc.create_incident_from_alert(incidents, ALERT, NOW)
        path = rapports.export_alerts_incidents_json([ALERT], incidents, self.folder / "r.json")
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(data["summary"]["incidents_by_status"]["OPEN"], 1)
        self.assertEqual(data["alerts"][0]["alert_id"], "R1-a")

    def test_t30_text_summary(self):
        incidents = []
        inc.create_incident_from_alert(incidents, ALERT, NOW)
        text = rapports.build_text_summary(demo_supervision(), None, [ALERT], incidents,
                                           [Anomaly("f", "ligne 1", "illisible", "UNRECOGNIZED_LINE")])
        self.assertIn("3 sur 7 services", text)
        self.assertIn("203.0.113.45 : R1", text)
        self.assertIn("dont 1 ouverts", text)
        self.assertIn("Anomalies détectées : 1", text)
        path = rapports.export_text_summary(text, self.folder / "resume.txt")
        self.assertEqual(path.read_text(encoding="utf-8"), text)

    def test_summary_without_data(self):
        text = rapports.build_text_summary(None, None, [], [], [])
        self.assertIn("aucune donnée", text)
        self.assertIn("Incidents non résolus : 0", text)

    def test_console_anomaly_limit(self):
        anomalies = [Anomaly("f", f"ligne {i}", "x", "UNRECOGNIZED_LINE") for i in range(5)]
        text = rapports.build_text_summary(None, None, [], [], anomalies, anomaly_limit=2)
        self.assertIn("Anomalies détectées : 5", text)
        self.assertIn("3 autre(s)", text)


if __name__ == "__main__":
    unittest.main()
