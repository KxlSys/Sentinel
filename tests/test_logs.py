"""Tests de src/logs.py (F3) — cas T12 à T22 du plan de tests.

Les journaux de test sont écrits dans un dossier temporaire avec ``line()``,
ce qui rend chaque cas lisible : une ligne = un événement.
"""

from __future__ import annotations

import random
import tempfile
import unittest
from datetime import timezone
from pathlib import Path

from tests._helpers import ROOT, assert_contract, write_lines
from src import logs
from src.exceptions import LogFileError
from src.models import RuleConfig, Severity, SshEventType

RULE = RuleConfig(enabled=True, failure_threshold=5, window_minutes=10, severity=Severity.HIGH)


def line(time: str, ip: str = "203.0.113.9", user: str = "root", ok: bool = False, port: int = 4000) -> str:
    """Ligne syslog sshd fictive. ``time`` = "HH:MM:SS" le 30 novembre."""
    verb = "Accepted" if ok else "Failed"
    return f"Nov 30 {time} srv sshd[1]: {verb} password for {user} from {ip} port {port} ssh2"


class LogTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def parse(self, lines, name="ssh.log"):
        return logs.parse_files([write_lines(self.folder, name, lines)], 2026, timezone.utc)

    def r1(self, lines, rule=RULE):
        return logs.detect_r1(self.parse(lines).events, rule)

    def r2(self, lines, rule=RULE):
        return logs.detect_r2(self.parse(lines).events, rule)


class ContractTest(unittest.TestCase):
    def test_public_functions_match_contract(self):
        assert_contract(self, logs, {
            "parse_line": ["line", "source_file", "line_number", "occurrence", "default_year", "default_tz"],
            "parse_files": ["paths", "default_year", "default_tz"],
            "compute_failure_stats": ["events"],
            "top_failing_ips": ["events", "limit"],
            "detect_r1": ["events", "rule"],
            "detect_r2": ["events", "rule"],
        })


class ParsingTest(LogTestCase):
    def test_t12_demo_log(self):
        result = logs.parse_files([ROOT / "data" / "ssh.log"], 2026, timezone.utc)
        self.assertEqual((result.total_lines, len(result.events), len(result.unrecognized), result.ignored_lines),
                         (41, 34, 5, 1))
        self.assertEqual(logs.top_failing_ips(result.events),
                         [("203.0.113.45", 6), ("198.51.100.23", 5), ("198.51.100.42", 5)])

    def test_supported_formats(self):
        result = self.parse([
            "2026-11-30T09:00:00Z srv sshd[1]: Failed password for bob from 198.51.100.1 port 1 ssh2",
            "2026-11-30T09:00:01.123+01:00 srv sshd[1]: Accepted publickey for bob from 198.51.100.1 port 2 ssh2",
            "Dec  1 00:00:05 srv sshd[1]: Accepted keyboard-interactive/pam for alice from 2001:db8::1 port 3 ssh2",
            "Nov 30 10:05:00 srv sshd[1]: User backup from 198.51.100.7 not allowed because not listed in AllowUsers",
            "Nov 30 10:00:02 srv sshd[1]: Failed password for invalid user guest from 198.51.100.7 port 4 ssh2",
        ])
        # Tri sur l'heure UTC : 09:00:01+01:00 = 08:00:01 UTC, donc AVANT 09:00:00Z.
        self.assertEqual([(e.user, e.event_type) for e in result.events], [
            ("bob", SshEventType.SUCCESS), ("bob", SshEventType.FAILURE), ("guest", SshEventType.FAILURE),
            ("backup", SshEventType.FAILURE), ("alice", SshEventType.SUCCESS)])
        self.assertEqual(result.unrecognized, [])

    def test_invalid_user_line_is_counted_but_not_a_failure(self):
        result = self.parse(["Nov 30 10:00:00 srv sshd[1]: Invalid user guest from 198.51.100.7 port 4"])
        self.assertEqual((len(result.events), result.ignored_lines, len(result.unrecognized)), (0, 1, 0))

    def test_t13_malformed_lines_are_counted(self):
        result = self.parse(["n'importe quoi", "Nov 30 08:00:00 srv sshd[1]: Failed password for",
                             "Nov 31 08:00:00 srv sshd[1]: Failed password for a from 192.0.2.1",
                             "Nov 30 08:00:00 srv CRON[2]: session opened",
                             "Nov 30 08:00:00 srv sshd[1]: Failed password for a from nom-d-hote port 1",
                             "sshd[7002]: Failed password for root from 10.0.0.2 port 55002 ssh2",  # sans date
                             ""])
        self.assertEqual(len(result.unrecognized), 6)
        self.assertEqual(result.unrecognized[0].location, "ligne 1")
        self.assertEqual(result.events, [])

    def test_t14_empty_file(self):
        result = self.parse([])
        self.assertEqual((result.events, result.unrecognized, self.r1([])), ([], [], []))

    def test_missing_file(self):
        with self.assertRaises(LogFileError):
            logs.parse_files([self.folder / "absent.log"], 2026, timezone.utc)


class R1Test(LogTestCase):
    def test_t16_r1_triggered_on_demo_log(self):
        events = logs.parse_files([ROOT / "data" / "ssh.log"], 2026, timezone.utc).events
        self.assertEqual(sorted(a.ip for a in logs.detect_r1(events, RULE)),
                         ["198.51.100.23", "198.51.100.99", "203.0.113.45"])

    def test_t16a_exact_threshold_triggers(self):
        alerts = self.r1([line(f"08:0{i}:00") for i in range(5)])  # 5 échecs, seuil 5
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0].rule, "R1")

    def test_t17_threshold_minus_one_does_not_trigger(self):
        self.assertEqual(self.r1([line(f"08:0{i}:00") for i in range(4)]), [])

    def test_t18a_exact_window_is_included(self):
        times = ["08:30:00", "08:32:00", "08:35:00", "08:38:00", "08:40:00"]  # 10 minutes pile
        self.assertEqual(len(self.r1([line(t) for t in times])), 1)

    def test_t18b_window_exceeded_by_one_second(self):
        times = ["08:30:00", "08:32:00", "08:35:00", "08:38:00", "08:40:01"]
        self.assertEqual(self.r1([line(t) for t in times]), [])

    def test_t15_unordered_lines_give_the_same_alert(self):
        lines = [line(f"08:0{i}:00") for i in range(6)]
        shuffled = lines[:]
        random.Random(1).shuffle(shuffled)
        self.assertEqual([a.alert_id for a in self.r1(lines)], [a.alert_id for a in self.r1(shuffled)])

    def test_t21_threshold_change(self):
        lines = [line(f"08:0{i}:00") for i in range(4)]  # 4 échecs en 3 minutes
        self.assertEqual(self.r1(lines, RuleConfig(True, 5, 10, Severity.HIGH)), [])        # seuil 5 : rien
        self.assertEqual(len(self.r1(lines, RuleConfig(True, 3, 10, Severity.HIGH))), 1)    # seuil 3 : alerte
        self.assertEqual(self.r1(lines, RuleConfig(True, 3, 1, Severity.HIGH)), [])         # fenêtre 1 min : 2 échecs max
        self.assertEqual(self.r1(lines, RuleConfig(False, 3, 10, Severity.HIGH)), [])       # règle désactivée

    def test_one_burst_gives_one_alert_with_all_its_failures(self):
        alerts = self.r1([line(f"08:0{i}:00") for i in range(6)], RuleConfig(True, 3, 10, Severity.HIGH))
        self.assertEqual(len(alerts), 1)
        self.assertEqual(len(alerts[0].event_ids), 6)

    def test_t22g_r1_counts_all_accounts_of_the_ip(self):
        alerts = self.r1([line(f"08:0{i}:00", user=f"user{i}") for i in range(5)])
        self.assertEqual(len(alerts), 1)


class R2Test(LogTestCase):
    FAILS = [line(f"09:0{i}:00", user="deploy", ip="198.51.100.23") for i in range(5)]

    def test_t19_success_after_failures(self):
        alerts = self.r2(self.FAILS + [line("09:06:00", user="deploy", ip="198.51.100.23", ok=True)])
        self.assertEqual([(a.rule, a.user, a.ip) for a in alerts], [("R2", "deploy", "198.51.100.23")])

    def test_t20_failures_too_old_do_not_trigger(self):
        self.assertEqual(self.r2(self.FAILS + [line("09:14:01", user="deploy", ip="198.51.100.23", ok=True)]), [])

    def test_t22d_same_ip_other_account_does_not_trigger(self):
        self.assertEqual(self.r2(self.FAILS + [line("09:06:00", user="alice", ip="198.51.100.23", ok=True)]), [])

    def test_t22d_same_ip_two_accounts_give_two_distinct_alerts(self):
        alice = [line(f"09:0{i}:30", user="alice", ip="198.51.100.23") for i in range(5)]
        alerts = self.r2(self.FAILS + alice + [line("09:06:00", user="deploy", ip="198.51.100.23", ok=True),
                                               line("09:06:30", user="alice", ip="198.51.100.23", ok=True)])
        self.assertEqual(sorted(a.user for a in alerts), ["alice", "deploy"])
        self.assertEqual(len({a.alert_id for a in alerts}), 2)

    def test_t22e_same_account_other_ip_does_not_trigger(self):
        self.assertEqual(self.r2(self.FAILS + [line("09:06:00", user="deploy", ip="198.51.100.99", ok=True)]), [])

    def test_t22f_two_successes_give_two_alerts(self):
        alerts = self.r2(self.FAILS + [line("09:06:00", user="deploy", ip="198.51.100.23", ok=True, port=1),
                                       line("09:07:00", user="deploy", ip="198.51.100.23", ok=True, port=2)])
        self.assertEqual(len(alerts), 2)


class DeduplicationTest(LogTestCase):
    def test_t22_same_file_read_twice(self):
        path = write_lines(self.folder, "a.log", [line(f"08:0{i}:00") for i in range(5)])
        result = logs.parse_files([path, path], 2026, timezone.utc)
        self.assertEqual((len(result.events), result.duplicates_ignored), (5, 5))

    def test_t22a_partially_redundant_files(self):
        lines = [line(f"08:0{i}:00") for i in range(6)]
        old = write_lines(self.folder, "auth.log.1", lines[:4])
        new = write_lines(self.folder, "auth.log", lines[2:])  # lignes 3 et 4 en commun
        result = logs.parse_files([old, new], 2026, timezone.utc)
        self.assertEqual((len(result.events), result.duplicates_ignored), (6, 2))

    def test_t22c_identical_lines_in_one_file_are_kept(self):
        same = line("08:00:00")
        result = self.parse([same, same, line("08:01:00"), line("08:02:00"), line("08:03:00")])
        self.assertEqual(len(result.events), 5)
        self.assertEqual(len(logs.detect_r1(result.events, RULE)), 1)  # les deux comptent pour le seuil

    def test_renamed_file_gives_the_same_ids(self):
        lines = [line("08:00:00")]
        first = self.parse(lines, "a.log").events[0].event_id
        second = self.parse(lines, "b.log").events[0].event_id
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
