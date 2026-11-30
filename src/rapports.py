"""F5 — Exports CSV, JSON et TXT, et résumé console.

Responsable : Membre D — branche ``feature/incidents-reports`` — Phase 3.
ÉTAT : NON IMPLÉMENTÉ. Seuls les contrats (signatures) sont figés ici.

Livrables (cahier des charges F5, §10) :
- rapport CSV de supervision ;
- rapport JSON des alertes et incidents ;
- résumé texte : services indisponibles, IP suspectes, incidents ouverts,
  anomalies détectées (affiché en console et exporté en TXT).

Dépendances autorisées : models, exceptions, incidents (pour ``write_json_atomic``).
"""

from __future__ import annotations

from pathlib import Path

from .models import Alert, Anomaly, Incident, LogParseResult, SupervisionReport


def export_supervision_csv(report: SupervisionReport, path: Path) -> Path:
    """Écrit un CSV (une ligne par service contrôlé). Renvoie le chemin écrit.
    Erreur : ``ReportError``."""
    raise NotImplementedError("rapports.export_supervision_csv — prévu en Phase 3 (Membre D)")


def export_alerts_incidents_json(alerts: list[Alert], incidents: list[Incident], path: Path) -> Path:
    """Écrit le rapport JSON des alertes et incidents. Erreur : ``ReportError``."""
    raise NotImplementedError("rapports.export_alerts_incidents_json — prévu en Phase 3 (Membre D)")


def build_text_summary(
    supervision: SupervisionReport | None,
    log_result: LogParseResult | None,
    alerts: list[Alert],
    incidents: list[Incident],
    anomalies: list[Anomaly],
) -> str:
    """Construit le résumé texte. Une section sans données affiche « aucune donnée »."""
    raise NotImplementedError("rapports.build_text_summary — prévu en Phase 3 (Membre D)")


def export_text_summary(summary: str, path: Path) -> Path:
    """Écrit le résumé texte (UTF-8). Erreur : ``ReportError``."""
    raise NotImplementedError("rapports.export_text_summary — prévu en Phase 3 (Membre D)")
