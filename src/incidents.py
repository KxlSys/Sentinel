"""F4/F5 — Alertes, incidents, transitions de statut et sauvegarde JSON.

- Un incident suit le cycle OPEN -> IN_PROGRESS -> RESOLVED (table
  ``models.ALLOWED_TRANSITIONS``) ; toute autre transition est refusée.
- Au plus un incident par alerte ; un identifiant inconnu ne crée jamais d'incident.
- Les fichiers sont écrits de façon atomique : on écrit un fichier temporaire
  puis on le renomme. Si l'écriture échoue, l'ancien fichier reste intact.
- Un fichier de sauvegarde illisible n'est JAMAIS écrasé : on signale l'erreur.

``now`` est toujours passé en paramètre : les tests peuvent fixer la date.
"""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

from .exceptions import DuplicateIncidentError, IncidentNotFoundError, InvalidTransitionError, PersistenceError
from .models import ALLOWED_TRANSITIONS, Alert, Incident, IncidentStatus, Severity, StatusChange

FORMAT_VERSION = 1


# ---- Persistance ---------------------------------------------------------


def write_json_atomic(data: Any, path: Path) -> None:
    """Écrit ``data`` en JSON (UTF-8) via un fichier temporaire du même dossier, puis ``os.replace``."""
    path = Path(path)
    temp_name = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, suffix=".tmp", delete=False) as temp:
            temp_name = temp.name
            json.dump(data, temp, ensure_ascii=False, indent=2)
            temp.flush()
            os.fsync(temp.fileno())  # données réellement écrites sur le disque
        os.replace(temp_name, path)  # remplacement atomique
    except (OSError, TypeError, ValueError) as exc:
        if temp_name and os.path.exists(temp_name):
            os.remove(temp_name)
        raise PersistenceError(f"écriture impossible de {path} : {exc}") from exc


def load_incidents(path: Path) -> list[Incident]:
    """Charge les incidents. Fichier absent : liste vide. Fichier corrompu : ``PersistenceError``."""
    return [incident_from_dict(item) for item in _load_list(path, "incidents")]


def save_incidents(incidents: list[Incident], path: Path) -> None:
    write_json_atomic({"version": FORMAT_VERSION, "incidents": [incident_to_dict(i) for i in incidents]}, path)


def load_alerts(path: Path) -> list[Alert]:
    """Charge les alertes. Fichier absent : liste vide. Fichier corrompu : ``PersistenceError``."""
    return [alert_from_dict(item) for item in _load_list(path, "alerts")]


def save_alerts(alerts: list[Alert], path: Path) -> None:
    write_json_atomic({"version": FORMAT_VERSION, "alerts": [alert_to_dict(a) for a in alerts]}, path)


def merge_alerts(existing: list[Alert], new: list[Alert]) -> tuple[list[Alert], int]:
    """Ajoute les nouvelles alertes sans doublon. Renvoie (liste fusionnée, nombre d'ajouts).

    Une alerte est déjà connue si (docs/contracts.md §8.5) :
    - même ``alert_id`` (R2 : même IP, même compte, même succès) ;
    - ou, pour R1 : même IP et au moins un événement en commun (même rafale).
    """
    merged = list(existing)
    added = 0
    for alert in new:
        if not any(_same_alert(alert, known) for known in merged):
            merged.append(alert)
            added += 1
    return merged, added


# ---- Incidents -----------------------------------------------------------


def create_incident(incidents: list[Incident], description: str, severity: Severity, now: datetime,
                    alert_id: str | None = None) -> Incident:
    """Crée un incident OPEN (identifiant suivant : INC-0001, INC-0002...) et l'ajoute à la liste."""
    numbers = [int(i.incident_id.split("-")[1]) for i in incidents if i.incident_id.startswith("INC-")]
    incident = Incident(
        incident_id=f"INC-{max(numbers, default=0) + 1:04d}",
        description=description, severity=severity, status=IncidentStatus.OPEN,
        created_at=now, updated_at=now, alert_id=alert_id,
        history=[StatusChange(None, IncidentStatus.OPEN, now, "création")],
    )
    incidents.append(incident)
    return incident


def create_incident_from_alert(incidents: list[Incident], alert: Alert, now: datetime) -> Incident:
    """Convertit une alerte en incident. ``DuplicateIncidentError`` si c'est déjà fait."""
    for incident in incidents:
        if incident.alert_id == alert.alert_id:
            raise DuplicateIncidentError(f"l'alerte {alert.alert_id} a déjà l'incident {incident.incident_id}")
    return create_incident(incidents, f"[{alert.rule}] {alert.description}", alert.severity, now, alert.alert_id)


def get_incident(incidents: list[Incident], incident_id: str) -> Incident:
    """Renvoie l'incident demandé (casse ignorée), sinon ``IncidentNotFoundError``."""
    wanted = incident_id.strip().upper()
    for incident in incidents:
        if incident.incident_id == wanted:
            return incident
    raise IncidentNotFoundError(f"incident inconnu : {incident_id.strip() or '(vide)'}")


def change_status(incidents: list[Incident], incident_id: str, new_status: IncidentStatus, now: datetime,
                  comment: str = "") -> Incident:
    """Applique une transition autorisée et l'ajoute à l'historique."""
    incident = get_incident(incidents, incident_id)
    allowed = ALLOWED_TRANSITIONS[incident.status]
    if new_status not in allowed:
        possible = ", ".join(s.value for s in allowed) or "aucune (incident résolu)"
        raise InvalidTransitionError(
            f"{incident.incident_id} : transition {incident.status.value} -> {new_status.value} interdite "
            f"(possible : {possible})")
    incident.history.append(StatusChange(incident.status, new_status, now, comment))
    incident.status = new_status
    incident.updated_at = now
    return incident


# ---- Conversion objets <-> JSON (utilisée aussi par rapports.py) -----------


def alert_to_dict(alert: Alert) -> dict[str, Any]:
    return {"alert_id": alert.alert_id, "rule": alert.rule, "timestamp": alert.timestamp.isoformat(),
            "ip": alert.ip, "user": alert.user, "severity": alert.severity.value,
            "description": alert.description, "event_ids": list(alert.event_ids)}


def alert_from_dict(data: dict[str, Any]) -> Alert:
    return Alert(data["alert_id"], data["rule"], datetime.fromisoformat(data["timestamp"]), data["ip"],
                 Severity(data["severity"]), data["description"], tuple(data.get("event_ids", [])), data.get("user"))


def incident_to_dict(incident: Incident) -> dict[str, Any]:
    return {
        "incident_id": incident.incident_id, "alert_id": incident.alert_id,
        "description": incident.description, "severity": incident.severity.value,
        "status": incident.status.value, "created_at": incident.created_at.isoformat(),
        "updated_at": incident.updated_at.isoformat(),
        "history": [{"from": c.from_status.value if c.from_status else None, "to": c.to_status.value,
                     "at": c.changed_at.isoformat(), "comment": c.comment} for c in incident.history],
    }


def incident_from_dict(data: dict[str, Any]) -> Incident:
    incident_id = data["incident_id"]
    # Format attendu « INC-<chiffres 0-9> » : sinon le numéro suivant ne peut pas être calculé
    # (int("ABC")). L'appelant (_load_list) signale alors le fichier, sans le modifier (ANO-AUDIT-003).
    numero = incident_id[4:] if isinstance(incident_id, str) and incident_id.startswith("INC-") else ""
    if not (numero.isascii() and numero.isdigit()):
        raise ValueError(f"identifiant d'incident invalide : {incident_id!r} (format attendu : INC-0001)")
    history = [StatusChange(IncidentStatus(c["from"]) if c["from"] else None, IncidentStatus(c["to"]),
                            datetime.fromisoformat(c["at"]), c.get("comment", "")) for c in data["history"]]
    return Incident(incident_id, data["description"], Severity(data["severity"]),
                    IncidentStatus(data["status"]), datetime.fromisoformat(data["created_at"]),
                    datetime.fromisoformat(data["updated_at"]), data.get("alert_id"), history)


# ---- Fonctions internes --------------------------------------------------


def _load_list(path: Path, key: str) -> list[dict[str, Any]]:
    path = Path(path)
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        items = data[key]
        if not isinstance(items, list):
            raise TypeError(f"« {key} » doit être une liste")
        # Vérifie dès maintenant que chaque élément est convertible (sinon : fichier corrompu).
        converter = incident_from_dict if key == "incidents" else alert_from_dict
        for item in items:
            converter(item)
        return items
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise PersistenceError(
            f"fichier de sauvegarde illisible : {path} ({type(exc).__name__}: {exc}). "
            "Il n'a pas été modifié : corrigez-le ou déplacez-le.") from exc


def _same_alert(alert: Alert, known: Alert) -> bool:
    if alert.alert_id == known.alert_id:
        return True
    return (alert.rule == known.rule == "R1" and alert.ip == known.ip
            and bool(set(alert.event_ids) & set(known.event_ids)))
