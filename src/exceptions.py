"""Exceptions métier d'ASSR Sentinel.

Toutes les erreurs prévues par l'application héritent de ``SentinelError``.
Le point d'entrée (``main.py``) intercepte ``SentinelError`` pour afficher un
message compréhensible au lieu d'une trace Python.

Règle : une exception métier porte un message en français, lisible par
l'utilisateur final, qui indique *quoi* et *où* (fichier, clé, identifiant).
"""


class SentinelError(Exception):
    """Classe de base de toutes les erreurs métier prévues."""


class ConfigError(SentinelError):
    """Configuration introuvable, illisible, JSON invalide ou valeur incorrecte."""


class InventoryError(SentinelError):
    """Fichier d'inventaire introuvable, illisible, ou de structure inexploitable.

    Un enregistrement de machine invalide n'est PAS une exception : il est
    rejeté et consigné comme anomalie (voir ``models.Anomaly``).
    """


class ScenarioError(SentinelError):
    """Fichier de scénarios de supervision introuvable ou de structure invalide."""


class LogFileError(SentinelError):
    """Fichier de journaux SSH introuvable ou illisible.

    Une ligne malformée n'est PAS une exception : elle est comptabilisée.
    """


class PersistenceError(SentinelError):
    """Lecture ou écriture impossible d'un fichier de persistance JSON."""


class IncidentNotFoundError(SentinelError):
    """L'identifiant d'incident demandé n'existe pas."""


class AlertNotFoundError(SentinelError):
    """L'identifiant d'alerte demandé n'existe pas."""


class InvalidTransitionError(SentinelError):
    """Transition de statut d'incident non autorisée."""


class DuplicateIncidentError(SentinelError):
    """Un incident existe déjà pour cette alerte."""


class ReportError(SentinelError):
    """Export de rapport impossible (répertoire, droits, données)."""
