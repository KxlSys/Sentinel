"""Tests de src/incidents.py (F4, F5) — cas T22 à T28 du plan de tests."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from tests._helpers import ROOT, assert_contract, write_lines
from src import incidents as inc
from src import logs
from src.exceptions import DuplicateIncidentError, IncidentNotFoundError, InvalidTransitionError, PersistenceError
from src.models import Alert, IncidentStatus, RuleConfig, Severity

NOW = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
RULE = RuleConfig(True, 5, 10, Severity.HIGH)


def alert(alert_id="R1-a", rule="R1", ip="203.0.113.9", events=("e1", "e2"), user=None):
    return Alert(alert_id, rule, NOW, ip, Severity.HIGH, "test", tuple(events), user)


class TempTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()


class ContractTest(unittest.TestCase):
    def test_public_functions_match_contract(self):
        assert_contract(self, inc, {
            "write_json_atomic": ["data", "path"],
            "load_incidents": ["path"], "save_incidents": ["incidents", "path"],
            "load_alerts": ["path"], "save_alerts": ["alerts", "path"],
            "merge_alerts": ["existing", "new"],
            "create_incident": ["incidents", "description", "severity", "now", "alert_id"],
            "create_incident_from_alert": ["incidents", "alert", "now"],
            "get_incident": ["incidents", "incident_id"],
            "change_status": ["incidents", "incident_id", "new_status", "now", "comment"],
        })


class IncidentLifecycleTest(unittest.TestCase):
    def test_t23_create_from_alert(self):
        incidents = []
        incident = inc.create_incident_from_alert(incidents, alert(), NOW)
        self.assertEqual((incident.incident_id, incident.status, incident.alert_id), ("INC-0001", IncidentStatus.OPEN, "R1-a"))
        self.assertEqual(incident.created_at, incident.updated_at)
        self.assertEqual(len(incident.history), 1)

    def test_t28_alert_cannot_be_converted_twice(self):
        incidents = []
        inc.create_incident_from_alert(incidents, alert(), NOW)
        with self.assertRaises(DuplicateIncidentError):
            inc.create_incident_from_alert(incidents, alert(), NOW)
        self.assertEqual(len(incidents), 1)

    def test_t24_valid_transitions_update_date_and_history(self):
        incidents = []
        inc.create_incident(incidents, "manuel", Severity.LOW, NOW)
        later = NOW + timedelta(hours=1)
        inc.change_status(incidents, "INC-0001", IncidentStatus.IN_PROGRESS, later, "pris en charge")
        incident = inc.change_status(incidents, "inc-0001", IncidentStatus.RESOLVED, later)
        self.assertEqual(incident.status, IncidentStatus.RESOLVED)
        self.assertEqual((incident.created_at, incident.updated_at), (NOW, later))
        self.assertEqual([c.to_status for c in incident.history],
                         [IncidentStatus.OPEN, IncidentStatus.IN_PROGRESS, IncidentStatus.RESOLVED])

    def test_t25_forbidden_transitions_leave_incident_unchanged(self):
        incidents = []
        inc.create_incident(incidents, "manuel", Severity.LOW, NOW)
        with self.assertRaises(InvalidTransitionError):
            inc.change_status(incidents, "INC-0001", IncidentStatus.RESOLVED, NOW)  # saut d'étape
        self.assertEqual((incidents[0].status, len(incidents[0].history)), (IncidentStatus.OPEN, 1))
        inc.change_status(incidents, "INC-0001", IncidentStatus.IN_PROGRESS, NOW)
        inc.change_status(incidents, "INC-0001", IncidentStatus.RESOLVED, NOW)
        with self.assertRaises(InvalidTransitionError):
            inc.change_status(incidents, "INC-0001", IncidentStatus.OPEN, NOW)  # retour arrière

    def test_t26_unknown_incident_creates_nothing(self):
        incidents = []
        with self.assertRaises(IncidentNotFoundError):
            inc.change_status(incidents, "INC-9999", IncidentStatus.IN_PROGRESS, NOW)
        self.assertEqual(incidents, [])

    def test_numbering_continues_after_existing_ids(self):
        incidents = []
        for _ in range(3):
            inc.create_incident(incidents, "x", Severity.LOW, NOW)
        self.assertEqual([i.incident_id for i in incidents], ["INC-0001", "INC-0002", "INC-0003"])


class PersistenceTest(TempTestCase):
    def test_t27_incidents_survive_a_restart(self):
        incidents = []
        inc.create_incident_from_alert(incidents, alert(), NOW)
        inc.change_status(incidents, "INC-0001", IncidentStatus.IN_PROGRESS, NOW, "commentaire é")
        path = self.folder / "out" / "incidents.json"
        inc.save_incidents(incidents, path)
        self.assertEqual(inc.load_incidents(path), incidents)  # « redémarrage » : relecture du fichier

    def test_alerts_round_trip_and_missing_file(self):
        path = self.folder / "alerts.json"
        self.assertEqual(inc.load_alerts(path), [])
        inc.save_alerts([alert(user="deploy", rule="R2")], path)
        self.assertEqual(inc.load_alerts(path), [alert(user="deploy", rule="R2")])

    def test_t27b_corrupted_file_is_reported_and_never_overwritten(self):
        path = self.folder / "incidents.json"
        path.write_text('{"version": 1, "incidents": [', encoding="utf-8")
        with self.assertRaises(PersistenceError):
            inc.load_incidents(path)
        self.assertEqual(path.read_text(encoding="utf-8"), '{"version": 1, "incidents": [')

    def test_t27c_malformed_incident_id_is_reported_and_never_overwritten(self):
        """ANO-AUDIT-003 : « INC-ABC » faisait planter la création suivante (int("ABC")).
        Choix documenté : le fichier entier est signalé illisible, jamais modifié ni vidé."""
        incidents = []
        inc.create_incident_from_alert(incidents, alert(), NOW)
        modele = inc.incident_to_dict(incidents[0])
        for bad_id in ("INC-ABC", "INC-", "INC-²", "ABC-0001", "INC-0001 ", 1):
            with self.subTest(incident_id=bad_id):
                path = self.folder / "incidents.json"
                path.write_text(json.dumps({"version": 1, "incidents": [{**modele, "incident_id": bad_id}]}),
                                encoding="utf-8")
                avant = path.read_bytes()
                with self.assertRaises(PersistenceError) as ctx:
                    inc.load_incidents(path)
                self.assertIn("identifiant d'incident invalide", str(ctx.exception))
                self.assertEqual(path.read_bytes(), avant)

    def test_failed_write_keeps_old_file_and_leaves_no_temp_file(self):
        path = self.folder / "data.json"
        inc.write_json_atomic({"ok": 1}, path)
        with self.assertRaises(PersistenceError):
            inc.write_json_atomic({"impossible": object()}, path)  # non sérialisable en JSON
        self.assertEqual(path.read_text(encoding="utf-8").replace(" ", "").replace("\n", ""), '{"ok":1}')
        self.assertEqual(os.listdir(self.folder), ["data.json"])


class AlertMergeTest(TempTestCase):
    def test_t22_reanalysis_adds_nothing(self):
        events = logs.parse_files([ROOT / "data" / "ssh.log"], 2026, timezone.utc).events
        detected = logs.detect_r1(events, RULE) + logs.detect_r2(events, RULE)
        merged, added = inc.merge_alerts([], detected)
        merged_again, added_again = inc.merge_alerts(merged, detected)
        self.assertEqual((added, added_again, len(merged_again)), (4, 0, 4))

    def test_r1_same_burst_seen_differently_is_merged(self):
        merged, added = inc.merge_alerts([alert("R1-a", events=("e1", "e2"))], [alert("R1-b", events=("e2", "e3"))])
        self.assertEqual(added, 0)

    def test_t22d_r2_alerts_of_different_accounts_are_never_merged(self):
        existing = [alert("R2-a", rule="R2", user="deploy", events=("f1", "s1"))]
        new = [alert("R2-b", rule="R2", user="alice", events=("f1", "s2"))]
        self.assertEqual(inc.merge_alerts(existing, new)[1], 1)

    def test_t22b_earlier_events_added(self):
        burst = [f"Nov 30 08:0{i}:00 srv sshd[1]: Failed password for root from 203.0.113.9 port {i} ssh2"
                 for i in range(5, 10)]
        success = "Nov 30 08:09:30 srv sshd[1]: Accepted password for root from 203.0.113.9 port 9 ssh2"
        earlier = ["Nov 30 08:01:00 srv sshd[1]: Failed password for root from 203.0.113.9 port 1 ssh2"]

        def detect(lines):
            events = logs.parse_files([write_lines(self.folder, "a.log", lines)], 2026, timezone.utc).events
            return logs.detect_r1(events, RULE) + logs.detect_r2(events, RULE)

        first = detect(burst + [success])
        second = detect(earlier + burst + [success])  # fichier complété en tête
        merged, added = inc.merge_alerts(first, second)
        self.assertEqual(added, 0)

    def test_t22h_threshold_change_keeps_existing_alerts(self):
        lines = [f"Nov 30 08:0{i}:00 srv sshd[1]: Failed password for root from 203.0.113.9 port {i} ssh2"
                 for i in range(5)]
        lines += [f"Nov 30 09:0{i}:00 srv sshd[1]: Failed password for root from 203.0.113.8 port {i} ssh2"
                  for i in range(3)]
        events = logs.parse_files([write_lines(self.folder, "a.log", lines)], 2026, timezone.utc).events
        with_5 = logs.detect_r1(events, RULE)
        with_3 = logs.detect_r1(events, RuleConfig(True, 3, 10, Severity.HIGH))
        merged, added = inc.merge_alerts(with_5, with_3)
        self.assertEqual((len(with_5), added, len(merged)), (1, 1, 2))  # seule la nouvelle rafale est ajoutée


if __name__ == "__main__":
    unittest.main()
