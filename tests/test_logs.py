"""Tests de src/logs.py.

ÉTAT : module NON IMPLÉMENTÉ (Phases 2-3, Membre C).
Seul le contrat d'interface est vérifié ici (noms et paramètres des fonctions
publiques, voir docs/contracts.md). Aucun test métier n'est simulé.

Tests métier À IMPLÉMENTER (voir docs/plan-de-tests.md) :
- T12 lignes valides (formats syslog et ISO 8601)
- T13 lignes malformées comptabilisées
- T14 fichier vide
- T15 ordre chronologique non garanti
- T16 R1 déclenchée
- T17 R1 non déclenchée (hors fenêtre)
- T18 limite exacte de la fenêtre
- T19 R2 déclenchée
- T20 R2 contre-exemple
- T21 seuils modifiés
- T22 déduplication (seconde analyse)
- top 3 des IP en échec
"""

from __future__ import annotations

import unittest

from tests._helpers import assert_contract
from src import logs


class LogsContractTest(unittest.TestCase):
    def test_public_functions_match_contract(self):
        assert_contract(self, logs, {
            "parse_line": ["line", "source_file", "line_number", "occurrence", "default_year", "default_tz"],
            "parse_files": ["paths", "default_year", "default_tz"],
            "compute_failure_stats": ["events"],
            "top_failing_ips": ["events", "limit"],
            "detect_r1": ["events", "rule"],
            "detect_r2": ["events", "rule"],
        })


if __name__ == "__main__":
    unittest.main()
