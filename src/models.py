"""Structures de données communes d'ASSR Sentinel.

Ce module ne contient QUE des définitions de données (énumérations et
dataclasses) et quelques propriétés de calcul triviales. Il ne lit ni n'écrit
aucun fichier et n'importe aucun autre module du projet : tous les autres
modules peuvent donc l'importer sans risque de dépendance circulaire.

Conventions :
- Toutes les dates sont des ``datetime`` *conscients du fuseau* (tzinfo défini).
- Les identifiants sont des chaînes de caractères.
- Les sérialisations JSON/CSV sont faites dans ``incidents.py`` et ``rapports.py``,
  pas ici.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum


# --------------------------------------------------------------------------
# Énumérations
# --------------------------------------------------------------------------


class Environment(StrEnum):
    """Environnement d'une machine (valeurs exactes attendues dans l'inventaire)."""

    PRODUCTION = "production"
    TEST = "test"


class ServiceStatus(StrEnum):
    """Résultat d'un contrôle de service."""

    UP = "UP"
    DOWN = "DOWN"
    ERROR = "ERROR"


class SshEventType(StrEnum):
    """Type d'événement d'authentification SSH."""

    SUCCESS = "SUCCESS"
    FAILURE = "FAILURE"


class Severity(StrEnum):
    """Gravité d'une alerte ou d'un incident."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class IncidentStatus(StrEnum):
    """Statut d'un incident."""

    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"


#: Transitions autorisées (cahier des charges F4) : OPEN -> IN_PROGRESS -> RESOLVED.
#: Toute transition absente de cette table doit être refusée par incidents.py.
ALLOWED_TRANSITIONS: dict[IncidentStatus, frozenset[IncidentStatus]] = {
    IncidentStatus.OPEN: frozenset({IncidentStatus.IN_PROGRESS}),
    IncidentStatus.IN_PROGRESS: frozenset({IncidentStatus.RESOLVED}),
    IncidentStatus.RESOLVED: frozenset(),
}


# --------------------------------------------------------------------------
# Anomalies (données rejetées ou non reconnues)
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Anomaly:
    """Donnée rejetée ou non reconnue, conservée pour le récapitulatif.

    source   : fichier concerné (ex. "data/inventory.json")
    location : position lisible (ex. "machine #3", "ligne 42")
    reason   : explication en français (ex. "adresse IPv4 invalide : 300.1.1.1")
    code     : code court et stable, utilisé par les tests au lieu du texte
               (ex. "DUPLICATE_ID", "INVALID_IP" ; liste dans docs/contracts.md)
    """

    source: str
    location: str
    reason: str
    code: str = ""


# --------------------------------------------------------------------------
# F1 — Inventaire
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Service:
    """Service TCP à contrôler sur une machine."""

    name: str
    port: int  # 1..65535
    timeout_seconds: float  # > 0


@dataclass(frozen=True)
class Machine:
    """Machine de l'inventaire."""

    machine_id: str  # unique dans l'inventaire
    name: str
    ip: str  # IPv4 valide, forme canonique
    environment: Environment
    services: tuple[Service, ...] = ()


@dataclass
class InventoryResult:
    """Résultat du chargement d'un inventaire : machines valides + anomalies."""

    machines: list[Machine] = field(default_factory=list)
    anomalies: list[Anomaly] = field(default_factory=list)


# --------------------------------------------------------------------------
# F2 — Supervision simulée
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class SupervisionResult:
    """Résultat d'un contrôle de service (lu dans le fichier de scénarios)."""

    machine_id: str
    port: int
    timestamp: datetime | None  # None : aucun résultat dans le scénario
    status: ServiceStatus
    service_name: str | None = None
    detail: str = ""


@dataclass
class StatusCounts:
    """Compteurs UP/DOWN/ERROR. Utilisé pour le bilan par machine et global."""

    up: int = 0
    down: int = 0
    error: int = 0

    @property
    def total(self) -> int:
        return self.up + self.down + self.error

    @property
    def availability_rate(self) -> float | None:
        """Part de services UP (0.0 à 1.0), ou ``None`` si aucun service.

        Renvoyer ``None`` évite toute division par zéro (inventaire vide).
        """
        if self.total == 0:
            return None
        return self.up / self.total


@dataclass
class SupervisionReport:
    """Bilan d'une supervision simulée."""

    results: list[SupervisionResult] = field(default_factory=list)
    per_machine: dict[str, StatusCounts] = field(default_factory=dict)
    overall: StatusCounts = field(default_factory=StatusCounts)
    anomalies: list[Anomaly] = field(default_factory=list)


# --------------------------------------------------------------------------
# F3 — Journaux SSH et détection
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class RuleConfig:
    """Paramètres d'une règle de détection (R1 ou R2), issus de config.json."""

    enabled: bool
    failure_threshold: int  # N
    window_minutes: int  # M
    severity: Severity


@dataclass(frozen=True)
class SshEvent:
    """Événement d'authentification SSH reconnu.

    event_id    : empreinte stable (voir docs/contracts.md, « Déduplication »)
    source_file : fichier d'origine
    line_number : numéro de ligne (1 = première ligne)
    raw_line    : ligne d'origine, sans le saut de ligne final
    """

    event_id: str
    timestamp: datetime
    ip: str
    user: str
    event_type: SshEventType
    source_file: str
    line_number: int
    raw_line: str


@dataclass
class LogParseResult:
    """Résultat de l'analyse d'un ou plusieurs fichiers de journaux."""

    events: list[SshEvent] = field(default_factory=list)
    unrecognized: list[Anomaly] = field(default_factory=list)
    #: lignes sshd reconnues mais volontairement non comptées comme tentatives
    #: (ex. « Invalid user … » qui précède « Failed password for invalid user … »,
    #: voir docs/formats-donnees.md §5) : comptées ici, jamais perdues en silence.
    ignored_lines: int = 0
    total_lines: int = 0
    duplicates_ignored: int = 0
    files_read: list[str] = field(default_factory=list)


@dataclass
class FailureStats:
    """Statistiques d'échecs SSH."""

    by_ip: dict[str, int] = field(default_factory=dict)
    by_user: dict[str, int] = field(default_factory=dict)


# --------------------------------------------------------------------------
# F4 — Alertes et incidents
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Alert:
    """Alerte produite par une règle de détection."""

    alert_id: str  # stable : même données -> même identifiant
    rule: str  # "R1" ou "R2"
    timestamp: datetime  # horodatage de l'événement déclencheur
    ip: str
    severity: Severity
    description: str
    event_ids: tuple[str, ...] = ()
    user: str | None = None


@dataclass(frozen=True)
class StatusChange:
    """Entrée de l'historique d'un incident."""

    from_status: IncidentStatus | None  # None pour la création
    to_status: IncidentStatus
    changed_at: datetime
    comment: str = ""


@dataclass
class Incident:
    """Incident de sécurité suivi par l'équipe."""

    incident_id: str  # ex. "INC-0001"
    description: str
    severity: Severity
    status: IncidentStatus
    created_at: datetime
    updated_at: datetime
    alert_id: str | None = None
    history: list[StatusChange] = field(default_factory=list)
