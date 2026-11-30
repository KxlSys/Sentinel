"""Tests de src/supervision.py.

ÉTAT : module NON IMPLÉMENTÉ (Phase 2, Membre B).
Seul le contrat d'interface est vérifié ici (noms et paramètres des fonctions
publiques, voir docs/contracts.md). Aucun test métier n'est simulé.

Tests métier À IMPLÉMENTER (voir docs/plan-de-tests.md) :
- T09 service UP
- T10 service DOWN, les autres services sont traités
- T11 service ERROR / service sans scénario
- résultat le plus récent retenu
- bilan par machine et global, inventaire vide sans division par zéro
- scénario remplacé sans changer le code
"""

from __future__ import annotations

import unittest

from tests._helpers import assert_contract
from src import supervision


class SupervisionContractTest(unittest.TestCase):
    def test_public_functions_match_contract(self):
        assert_contract(self, supervision, {
            "load_scenarios": ["path"],
            "run_simulation": ["machines", "scenarios"],
        })


if __name__ == "__main__":
    unittest.main()
