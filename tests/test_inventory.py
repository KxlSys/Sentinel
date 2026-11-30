"""Tests de src/inventory.py.

ÉTAT : module NON IMPLÉMENTÉ (Phase 1, Membre A).
Seul le contrat d'interface est vérifié ici (noms et paramètres des fonctions
publiques, voir docs/contracts.md). Aucun test métier n'est simulé.

Tests métier À IMPLÉMENTER (voir docs/plan-de-tests.md) :
- T01 inventaire valide (JSON et CSV)
- T02 inventaire vide : 0 machine, pas d'exception
- T03 identifiant dupliqué : 2e occurrence rejetée + anomalie
- T04 IPv4 invalide (192.0.2.300, 999.0.2.1)
- T05 port hors 1-65535 (0, 70000)
- T06 champs obligatoires manquants
- T07 fichier introuvable : InventoryError
- T08 JSON invalide : InventoryError
- T31 inventaire inédit (fichier temporaire)
- filtre par environnement
"""

from __future__ import annotations

import unittest

from tests._helpers import assert_contract
from src import inventory


class InventoryContractTest(unittest.TestCase):
    def test_public_functions_match_contract(self):
        assert_contract(self, inventory, {
            "load_inventory": ["path", "default_timeout_seconds"],
            "is_valid_ipv4": ["value"],
            "filter_by_environment": ["machines", "environment"],
        })


if __name__ == "__main__":
    unittest.main()
