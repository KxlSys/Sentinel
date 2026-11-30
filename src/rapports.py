"""F5 — Rapports : CSV de supervision, JSON des alertes et incidents, résumé texte.

Les fonctions ``export_*`` écrivent un fichier et renvoient son chemin.
``build_text_summary`` construit le résumé affiché en console et exporté en TXT.
"""

from __future__ import annotations

import csv
from pathlib import Path

from .exceptions import PersistenceError, ReportError
from .incidents import alert_to_dict, incident_to_dict, write_json_atomic
from .models import (Alert, Anomaly, Incident, IncidentStatus, LogParseResult, ServiceStatus,
                     SshEventType, SupervisionReport)


def export_supervision_csv(report: SupervisionReport, path: Path) -> Path:
    """Une ligne par service contrôlé."""
    path = Path(path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["machine_id", "service", "port", "statut", "horodatage", "detail"])
            for r in report.results:
                writer.writerow([r.machine_id, r.service_name or "", r.port, r.status.value,
                                 r.timestamp.isoformat() if r.timestamp else "", r.detail])
    except OSError as exc:
        raise ReportError(f"export CSV impossible ({path}) : {exc}") from exc
    return path


def export_alerts_incidents_json(alerts: list[Alert], incidents: list[Incident], path: Path) -> Path:
    data = {
        "summary": {
            "alerts": len(alerts),
            "incidents": len(incidents),
            "incidents_by_status": {s.value: sum(1 for i in incidents if i.status is s) for s in IncidentStatus},
        },
        "alerts": [alert_to_dict(a) for a in alerts],
        "incidents": [incident_to_dict(i) for i in incidents],
    }
    try:
        write_json_atomic(data, Path(path))
    except PersistenceError as exc:
        raise ReportError(f"export JSON impossible : {exc}") from exc
    return Path(path)


def build_text_summary(supervision: SupervisionReport | None, log_result: LogParseResult | None,
                       alerts: list[Alert], incidents: list[Incident], anomalies: list[Anomaly],
                       anomaly_limit: int | None = None) -> str:
    """Résumé : services indisponibles, IP suspectes, incidents ouverts, anomalies.

    ``anomaly_limit`` : nombre maximal d'anomalies détaillées (None = toutes, pour le fichier TXT).
    """
    lines = ["RÉSUMÉ ASSR SENTINEL", "=" * 40, ""]

    lines.append("Services indisponibles")
    if supervision is None:
        lines.append("  aucune donnée (supervision non exécutée)")
    else:
        down = [r for r in supervision.results if r.status is not ServiceStatus.UP]
        rate = supervision.overall.availability_rate
        lines.append(f"  {len(down)} sur {supervision.overall.total} services"
                     + (f" (disponibilité {rate:.0%})" if rate is not None else ""))
        lines += [f"  - {r.machine_id} {r.service_name} :{r.port} {r.status.value} {r.detail}".rstrip() for r in down]

    lines += ["", "IP suspectes (alertes R1 / R2)"]
    suspects: dict[str, set[str]] = {}
    for alert in alerts:
        suspects.setdefault(alert.ip, set()).add(alert.rule)
    if suspects:
        lines += [f"  - {ip} : {', '.join(sorted(rules))}" for ip, rules in sorted(suspects.items())]
    else:
        lines.append("  aucune")
    if log_result is not None:
        failures = sum(1 for e in log_result.events if e.event_type is SshEventType.FAILURE)
        lines.append(f"  ({len(log_result.events)} événements SSH analysés, dont {failures} échecs)")

    not_resolved = [i for i in incidents if i.status is not IncidentStatus.RESOLVED]
    opened = sum(1 for i in incidents if i.status is IncidentStatus.OPEN)
    lines += ["", f"Incidents non résolus : {len(not_resolved)} (dont {opened} ouverts, sur {len(incidents)} au total)"]
    lines += [f"  - {i.incident_id} [{i.status.value}] {i.severity.value} : {i.description}" for i in not_resolved]

    shown = anomalies if anomaly_limit is None else anomalies[:anomaly_limit]
    lines += ["", f"Anomalies détectées : {len(anomalies)}"]
    lines += [f"  - [{a.code}] {a.source}, {a.location} : {a.reason}" for a in shown]
    if len(shown) < len(anomalies):
        lines.append(f"  ... {len(anomalies) - len(shown)} autre(s) : voir le fichier resume.txt")
    return "\n".join(lines) + "\n"


def export_text_summary(summary: str, path: Path) -> Path:
    path = Path(path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(summary, encoding="utf-8")
    except OSError as exc:
        raise ReportError(f"export TXT impossible ({path}) : {exc}") from exc
    return path
