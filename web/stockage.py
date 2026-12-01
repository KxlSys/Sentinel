"""Lecture et écriture des fichiers JSON de l'interface web, protégées contre les accès simultanés.

Le serveur waitress traite plusieurs requêtes en parallèle (threads). Sans précaution, deux
actions simultanées (ex. deux analyses) pourraient lire puis réécrire le même fichier et perdre
une modification. Règle simple : toute opération qui MODIFIE des données s'exécute sous le
verrou ``VERROU`` (une seule à la fois) ; l'écriture elle-même est atomique (fichier temporaire
puis remplacement), comme dans le moteur. Limite : un seul processus serveur (pas plusieurs
instances en parallèle), ce qui correspond au déploiement prévu.
"""

from __future__ import annotations

import json
import threading
from functools import wraps
from pathlib import Path
from typing import Any

from src.exceptions import PersistenceError
from src.incidents import write_json_atomic

#: Verrou unique (réentrant) des écritures web.
VERROU = threading.RLock()


def exclusif(fonction):
    """Décorateur : exécute la fonction sous ``VERROU`` (une opération d'écriture à la fois)."""

    @wraps(fonction)
    def enveloppe(*args, **kwargs):
        with VERROU:
            return fonction(*args, **kwargs)

    return enveloppe


def lire_json(chemin: Path, defaut: Any) -> Any:
    """Lit un fichier JSON ; renvoie ``defaut`` s'il n'existe pas.

    Fichier présent mais illisible : ``PersistenceError`` (il n'est jamais écrasé).
    """
    chemin = Path(chemin)
    if not chemin.exists():
        return defaut
    try:
        return json.loads(chemin.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PersistenceError(f"fichier illisible : {chemin.name} ({exc}) — il n'a pas été modifié") from exc


def ecrire_json(donnees: Any, chemin: Path) -> None:
    """Écriture atomique (réutilise ``write_json_atomic`` du moteur)."""
    write_json_atomic(donnees, Path(chemin))
