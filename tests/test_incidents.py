"""Tests de src/incidents.py.

ÉTAT : module NON IMPLÉMENTÉ (Phase 3, Membre D).
Seul le contrat d'interface est vérifié ici (noms et paramètres des fonctions
publiques, voir docs/contracts.md). Aucun test métier n'est simulé.

Tests métier À IMPLÉMENTER (voir docs/plan-de-tests.md) :
- T23 création d'incident
- T24 transition valide
- T25 transition interdite
- T26 incident inexistant
- T27 persistance après redémarrage
- T28 pas de doublon d'incident
- fichier de persistance corrompu jamais écrasé
"""

from __future__ import annotations

import unittest

from tests._helpers import assert_contract
from src import incidents


class IncidentsContractTest(unittest.TestCase):
    def test_public_functions_match_contract(self):
        assert_contract(self, incidents, {
            "write_json_atomic": ["data", "path"],
            "load_incidents": ["path"],
            "save_incidents": ["incidents", "path"],
            "load_alerts": ["path"],
            "save_alerts": ["alerts", "path"],
            "merge_alerts": ["existing", "new"],
            "create_incident": ["incidents", "description", "severity", "now", "alert_id"],
            "create_incident_from_alert": ["incidents", "alert", "now"],
            "get_incident": ["incidents", "incident_id"],
            "change_status": ["incidents", "incident_id", "new_status", "now", "comment"],
        })


if __name__ == "__main__":
    unittest.main()
