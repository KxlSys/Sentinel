"""F4/F5 — Alertes, incidents, transitions de statut et persistance JSON.

Responsable : Membre D — branche ``feature/incidents-reports`` — Phase 3.
ÉTAT : NON IMPLÉMENTÉ. Seuls les contrats (signatures) sont figés ici.

Règles à respecter (cahier des charges F4, F5, §6) :
- transitions : OPEN -> IN_PROGRESS -> RESOLVED uniquement
  (table ``models.ALLOWED_TRANSITIONS``) ; sinon ``InvalidTransitionError`` ;
- identifiant inconnu : ``IncidentNotFoundError``, aucun incident créé implicitement ;
- au plus UN incident par alerte (``DuplicateIncidentError``) ;
- dates de création et de dernière modification + historique conservés ;
- persistance JSON entre deux exécutions, écriture atomique, et un fichier
  existant illisible n'est JAMAIS écrasé (``PersistenceError``).

``now`` est passé en paramètre pour rendre les fonctions testables.
Dépendances autorisées : models, exceptions.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from .models import Alert, Incident, IncidentStatus, Severity


# ---- Persistance ---------------------------------------------------------


def write_json_atomic(data: Any, path: Path) -> None:
    """Écrit ``data`` en JSON dans un fichier temporaire du même répertoire,
    puis le renomme sur ``path`` (``os.replace``). Erreur : ``PersistenceError``.
    Utilisée aussi par rapports.py.
    """
    raise NotImplementedError("incidents.write_json_atomic — prévu en Phase 3 (Membre D)")


def load_incidents(path: Path) -> list[Incident]:
    """Charge les incidents. Fichier absent : liste vide. JSON invalide : ``PersistenceError``."""
    raise NotImplementedError("incidents.load_incidents — prévu en Phase 3 (Membre D)")


def save_incidents(incidents: list[Incident], path: Path) -> None:
    """Sauvegarde atomique des incidents."""
    raise NotImplementedError("incidents.save_incidents — prévu en Phase 3 (Membre D)")


def load_alerts(path: Path) -> list[Alert]:
    """Charge les alertes. Fichier absent : liste vide. JSON invalide : ``PersistenceError``."""
    raise NotImplementedError("incidents.load_alerts — prévu en Phase 3 (Membre D)")


def save_alerts(alerts: list[Alert], path: Path) -> None:
    """Sauvegarde atomique des alertes."""
    raise NotImplementedError("incidents.save_alerts — prévu en Phase 3 (Membre D)")


def merge_alerts(existing: list[Alert], new: list[Alert]) -> tuple[list[Alert], int]:
    """Fusionne sans doublon (clé : ``alert_id``). Renvoie (liste fusionnée, nombre d'ajouts)."""
    raise NotImplementedError("incidents.merge_alerts — prévu en Phase 3 (Membre D)")


# ---- Incidents -----------------------------------------------------------


def create_incident(
    incidents: list[Incident],
    description: str,
    severity: Severity,
    now: datetime,
    alert_id: str | None = None,
) -> Incident:
    """Crée un incident OPEN (identifiant suivant, ex. "INC-0004") et l'ajoute à ``incidents``."""
    raise NotImplementedError("incidents.create_incident — prévu en Phase 3 (Membre D)")


def create_incident_from_alert(incidents: list[Incident], alert: Alert, now: datetime) -> Incident:
    """Convertit une alerte en incident. ``DuplicateIncidentError`` si déjà fait."""
    raise NotImplementedError("incidents.create_incident_from_alert — prévu en Phase 3 (Membre D)")


def get_incident(incidents: list[Incident], incident_id: str) -> Incident:
    """Renvoie l'incident demandé, ou lève ``IncidentNotFoundError``."""
    raise NotImplementedError("incidents.get_incident — prévu en Phase 3 (Membre D)")


def change_status(
    incidents: list[Incident],
    incident_id: str,
    new_status: IncidentStatus,
    now: datetime,
    comment: str = "",
) -> Incident:
    """Applique une transition autorisée, met à jour ``updated_at`` et l'historique.

    Erreurs : ``IncidentNotFoundError``, ``InvalidTransitionError``.
    """
    raise NotImplementedError("incidents.change_status — prévu en Phase 3 (Membre D)")
