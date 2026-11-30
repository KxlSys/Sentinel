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


def make_project(folder: Path) -> Path:
    """Copie config.json et data/ dans ``folder`` (dossier temporaire) et renvoie le chemin de la config.

    Les tests qui écrivent (alertes, incidents, rapports) travaillent ainsi dans ce
    dossier, jamais dans le out/ du dépôt.
    """
    import shutil

    shutil.copy(ROOT / "config.json", folder / "config.json")
    shutil.copytree(ROOT / "data", folder / "data")
    return folder / "config.json"


def write_lines(folder: Path, name: str, lines: list[str]) -> Path:
    """Crée un fichier texte (UTF-8) avec les lignes données ; renvoie son chemin."""
    path = folder / name
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    return path
