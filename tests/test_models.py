"""Tests de src/models.py : valeurs imposées par le cahier des charges."""

from __future__ import annotations

import unittest

from tests._helpers import ROOT  # noqa: F401  (ajoute la racine au chemin d'import)
from src.models import (
    ALLOWED_TRANSITIONS,
    Environment,
    IncidentStatus,
    ServiceStatus,
    SshEventType,
    StatusCounts,
)


class ModelsTest(unittest.TestCase):
    def test_enum_values_match_specification(self):
        self.assertEqual({e.value for e in Environment}, {"production", "test"})
        self.assertEqual({s.value for s in ServiceStatus}, {"UP", "DOWN", "ERROR"})
        self.assertEqual({t.value for t in SshEventType}, {"SUCCESS", "FAILURE"})
        self.assertEqual({s.value for s in IncidentStatus}, {"OPEN", "IN_PROGRESS", "RESOLVED"})

    def test_only_forward_transitions_are_allowed(self):
        allowed = {(src, dst) for src, dsts in ALLOWED_TRANSITIONS.items() for dst in dsts}
        self.assertEqual(
            allowed,
            {
                (IncidentStatus.OPEN, IncidentStatus.IN_PROGRESS),
                (IncidentStatus.IN_PROGRESS, IncidentStatus.RESOLVED),
            },
        )
        self.assertEqual(set(ALLOWED_TRANSITIONS), set(IncidentStatus))

    def test_availability_rate_without_services_has_no_division_by_zero(self):
        self.assertIsNone(StatusCounts().availability_rate)

    def test_availability_rate(self):
        counts = StatusCounts(up=3, down=1, error=0)
        self.assertEqual(counts.total, 4)
        self.assertAlmostEqual(counts.availability_rate, 0.75)


if __name__ == "__main__":
    unittest.main()
