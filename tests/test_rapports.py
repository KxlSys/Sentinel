"""Tests de src/rapports.py.

ÉTAT : module NON IMPLÉMENTÉ (Phase 3, Membre D).
Seul le contrat d'interface est vérifié ici (noms et paramètres des fonctions
publiques, voir docs/contracts.md). Aucun test métier n'est simulé.

Tests métier À IMPLÉMENTER (voir docs/plan-de-tests.md) :
- T29 export CSV
- T30 export JSON et TXT
- résumé avec sections vides
"""

from __future__ import annotations

import unittest

from tests._helpers import assert_contract
from src import rapports


class RapportsContractTest(unittest.TestCase):
    def test_public_functions_match_contract(self):
        assert_contract(self, rapports, {
            "export_supervision_csv": ["report", "path"],
            "export_alerts_incidents_json": ["alerts", "incidents", "path"],
            "build_text_summary": ["supervision", "log_result", "alerts", "incidents", "anomalies"],
            "export_text_summary": ["summary", "path"],
        })


if __name__ == "__main__":
    unittest.main()
