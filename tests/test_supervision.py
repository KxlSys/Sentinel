"""Tests de src/supervision.py (F2) — cas T09 à T11b. Aucun accès réseau."""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from tests._helpers import ROOT, assert_contract
from src import supervision
from src.exceptions import ScenarioError
from src.inventory import load_inventory
from src.models import Environment, Machine, Service, ServiceStatus, SupervisionResult

T0 = datetime(2026, 11, 30, 9, 0, tzinfo=timezone.utc)
WEB = Machine("web", "web", "192.0.2.1", Environment.PRODUCTION, (Service("ssh", 22, 3), Service("http", 80, 3)))


def result(status, port=22, minutes=0, machine_id="web"):
    return SupervisionResult(machine_id, port, T0 + timedelta(minutes=minutes), ServiceStatus(status))


class ContractTest(unittest.TestCase):
    def test_public_functions_match_contract(self):
        assert_contract(self, supervision, {
            "load_scenarios": ["path", "default_tz"],
            "run_simulation": ["machines", "scenarios"],
        })


class DemoScenarioTest(unittest.TestCase):
    def setUp(self):
        machines = load_inventory(ROOT / "data" / "inventory.json", 3.0).machines
        scenarios, self.load_anomalies = supervision.load_scenarios(ROOT / "data" / "scenarios.json")
        self.report = supervision.run_simulation(machines, scenarios)

    def status(self, machine_id, port):
        return next(r.status for r in self.report.results if (r.machine_id, r.port) == (machine_id, port))

    def test_t09_t10_t11_statuses(self):
        self.assertEqual(self.status("srv-web-01", 80), ServiceStatus.UP)
        self.assertEqual(self.status("srv-web-01", 443), ServiceStatus.DOWN)
        self.assertEqual(self.status("srv-db-01", 5432), ServiceStatus.ERROR)

    def test_most_recent_result_wins(self):
        self.assertEqual(self.status("srv-test-01", 8080), ServiceStatus.DOWN)

    def test_summaries(self):
        overall = self.report.overall
        self.assertEqual((overall.up, overall.down, overall.error), (4, 2, 1))
        web = self.report.per_machine["srv-web-01"]
        self.assertEqual((web.up, web.down, web.error), (2, 1, 0))

    def test_invalid_entry_and_unknown_target_are_reported(self):
        self.assertEqual([a.code for a in self.load_anomalies], ["INVALID_SCENARIO"])
        self.assertEqual([a.code for a in self.report.anomalies], ["UNKNOWN_TARGET"])


class RulesTest(unittest.TestCase):
    def test_t11_service_without_scenario_is_error(self):
        report = supervision.run_simulation([WEB], [result("UP", port=22)])
        http = next(r for r in report.results if r.port == 80)
        self.assertEqual(http.status, ServiceStatus.ERROR)
        self.assertIn("MISSING_SCENARIO", [a.code for a in report.anomalies])

    def test_t11b_same_time_contradictory_results_keep_the_worst(self):
        report = supervision.run_simulation([WEB], [result("UP"), result("DOWN"), result("UP", port=80)])
        self.assertEqual(report.results[0].status, ServiceStatus.DOWN)
        self.assertIn("CONFLICTING_RESULTS", [a.code for a in report.anomalies])

    def test_older_result_does_not_override_newer(self):
        report = supervision.run_simulation([WEB], [result("UP", minutes=5), result("ERROR", minutes=1),
                                                    result("UP", port=80)])
        self.assertEqual(report.results[0].status, ServiceStatus.UP)

    def test_empty_inventory_has_no_division_by_zero(self):
        report = supervision.run_simulation([], [result("UP")])
        self.assertEqual(report.overall.total, 0)
        self.assertIsNone(report.overall.availability_rate)


class ScenarioFileTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = Path(self._tmp.name) / "scenarios.json"

    def tearDown(self):
        self._tmp.cleanup()

    def test_missing_file_and_invalid_json(self):
        with self.assertRaises(ScenarioError):
            supervision.load_scenarios(self.path)
        self.path.write_text("{", encoding="utf-8")
        with self.assertRaises(ScenarioError):
            supervision.load_scenarios(self.path)

    def test_timestamp_without_timezone_uses_default(self):
        self.path.write_text(json.dumps({"results": [
            {"machine_id": "web", "port": 22, "timestamp": "2026-11-30T09:00:00", "status": "up"}]}), encoding="utf-8")
        plus_one = timezone(timedelta(hours=1))
        results, anomalies = supervision.load_scenarios(self.path, plus_one)
        self.assertEqual(anomalies, [])
        self.assertEqual(results[0].timestamp.utcoffset(), timedelta(hours=1))
        self.assertEqual(results[0].status, ServiceStatus.UP)


if __name__ == "__main__":
    unittest.main()
