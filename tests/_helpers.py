"""Outils partagés par les tests (pas de test ici).

``assert_contract`` vérifie qu'un module expose les fonctions publiques
documentées dans docs/contracts.md avec les paramètres attendus, dans l'ordre.
Si un membre modifie une signature, ce test échoue : il faut alors mettre à
jour docs/contracts.md ET prévenir l'équipe (risque d'incompatibilité).
"""

from __future__ import annotations

import inspect
import sys
import unittest
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parent.parent

# Permet « python -m unittest discover -s tests » depuis la racine comme depuis ailleurs.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def assert_contract(test: unittest.TestCase, module: ModuleType, expected: dict[str, list[str]]) -> None:
    for name, params in expected.items():
        with test.subTest(function=name):
            func = getattr(module, name, None)
            test.assertTrue(callable(func), f"{module.__name__}.{name} est absente ou non appelable")
            actual = list(inspect.signature(func).parameters)
            test.assertEqual(actual, params, f"signature de {module.__name__}.{name} différente du contrat")
