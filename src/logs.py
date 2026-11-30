"""F3 — Analyse des journaux SSH, statistiques et détection R1/R2.

Responsable : Membre C — branche ``feature/ssh-detection`` — Phases 2-3.
ÉTAT : NON IMPLÉMENTÉ. Seuls les contrats (signatures) sont figés ici.

Règles à respecter (cahier des charges F3, §6, §11) :
- plusieurs formats de lignes (voir docs/formats-donnees.md) ;
- lignes non reconnues COMPTABILISÉES (``Anomaly``), jamais supprimées en silence ;
- fichiers vides acceptés (0 événement, pas d'erreur) ;
- détection fondée sur les horodatages, PAS sur l'ordre du fichier ;
- R1 : au moins N échecs pour une même IP dans une fenêtre de M minutes ;
- R2 : un succès pour (compte, IP) précédé d'au moins N échecs pour ce même
  (compte, IP) dans les M minutes précédant ce succès ;
- N, M et la gravité viennent de ``RuleConfig`` (config.json), jamais codés en dur ;
- identifiants d'événements et d'alertes stables (déduplication).

Dépendances autorisées : models, exceptions.
"""

from __future__ import annotations

from datetime import tzinfo
from pathlib import Path

from .models import Alert, FailureStats, LogParseResult, RuleConfig, SshEvent


def parse_line(
    line: str,
    source_file: str,
    line_number: int,
    occurrence: int,
    default_year: int,
    default_tz: tzinfo,
) -> SshEvent | None:
    """Analyse une ligne. Renvoie ``None`` si la ligne n'est pas un événement reconnu.

    ``occurrence`` : rang (0, 1, 2...) de cette ligne identique dans son fichier ;
    il entre dans le calcul de ``event_id`` pour ne pas fusionner deux
    occurrences légitimes d'une même ligne.
    """
    raise NotImplementedError("logs.parse_line — prévu en Phase 2 (Membre C)")


def parse_files(paths: list[Path], default_year: int, default_tz: tzinfo) -> LogParseResult:
    """Analyse un ou plusieurs fichiers ; déduplique les événements par ``event_id``.

    Erreurs : ``LogFileError`` si un fichier est introuvable ou illisible.
    """
    raise NotImplementedError("logs.parse_files — prévu en Phase 2 (Membre C)")


def compute_failure_stats(events: list[SshEvent]) -> FailureStats:
    """Compte les échecs par IP et par compte."""
    raise NotImplementedError("logs.compute_failure_stats — prévu en Phase 2 (Membre C)")


def top_failing_ips(events: list[SshEvent], limit: int = 3) -> list[tuple[str, int]]:
    """Renvoie les ``limit`` IP ayant le plus d'échecs (égalité : tri par IP)."""
    raise NotImplementedError("logs.top_failing_ips — prévu en Phase 2 (Membre C)")


def detect_r1(events: list[SshEvent], rule: RuleConfig) -> list[Alert]:
    """Règle R1 : N échecs pour une même IP en M minutes. Liste vide si règle désactivée."""
    raise NotImplementedError("logs.detect_r1 — prévu en Phase 3 (Membre C)")


def detect_r2(events: list[SshEvent], rule: RuleConfig) -> list[Alert]:
    """Règle R2 : succès après au moins N échecs (même compte, même IP) en M minutes."""
    raise NotImplementedError("logs.detect_r2 — prévu en Phase 3 (Membre C)")
