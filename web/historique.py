"""Historique des opérations de l'interface web (50 dernières, persistance JSON).

Chaque entrée décrit une opération RÉELLEMENT exécutée : date, action, jeu de données, résultat
(texte produit à partir des valeurs calculées) et succès / échec.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from .stockage import VERROU, ecrire_json, lire_json

MAX_OPERATIONS = 50


def chemin(web_root: Path) -> Path:
    return Path(web_root) / "historique.json"


def ajouter(web_root: Path, action: str, jeu: str, resultat: str, succes: bool = True) -> None:
    """Ajoute une opération (sous verrou) et ne garde que les 50 plus récentes."""
    with VERROU:
        donnees = lire_json(chemin(web_root), {"version": 1, "operations": []})
        operations = donnees.get("operations", [])
        operations.append({"date": datetime.now(timezone.utc).isoformat(timespec="seconds"), "action": action,
                           "jeu": jeu, "resultat": resultat, "succes": bool(succes)})
        ecrire_json({"version": 1, "operations": operations[-MAX_OPERATIONS:]}, chemin(web_root))


def lister(web_root: Path) -> list[dict]:
    """Opérations, de la plus récente à la plus ancienne."""
    donnees = lire_json(chemin(web_root), {"operations": []})
    operations = []
    for op in reversed(donnees.get("operations", [])):
        op = dict(op)
        op["date"] = datetime.fromisoformat(op["date"])
        operations.append(op)
    return operations
