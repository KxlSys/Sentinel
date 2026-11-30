"""F2 — Supervision simulée des services (aucun accès réseau).

Les statuts UP / DOWN / ERROR sont LUS dans un fichier de scénarios JSON :
remplacer ce fichier suffit à changer le résultat, sans toucher au code.

Règles (décisions INT-03 à INT-05) :
- plusieurs résultats pour un même (machine, port) : le plus récent est retenu ;
- même horodatage et statuts différents : le plus défavorable (ERROR > DOWN > UP) ;
- service de l'inventaire sans résultat : ERROR + anomalie ;
- résultat visant une machine ou un port absent de l'inventaire : anomalie.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone, tzinfo
from pathlib import Path

from .exceptions import ScenarioError
from .models import Anomaly, Machine, ServiceStatus, StatusCounts, SupervisionReport, SupervisionResult

#: Plus le nombre est grand, plus le statut est défavorable.
STATUS_SEVERITY = {ServiceStatus.UP: 0, ServiceStatus.DOWN: 1, ServiceStatus.ERROR: 2}


def load_scenarios(path: Path, default_tz: tzinfo = timezone.utc) -> tuple[list[SupervisionResult], list[Anomaly]]:
    """Lit le fichier de scénarios. Renvoie (résultats valides, anomalies des entrées invalides).

    Erreurs : ``ScenarioError`` si le fichier est introuvable, illisible, n'est pas
    du JSON valide ou ne contient pas de liste « results ».
    """
    path = Path(path)
    if not path.is_file():
        raise ScenarioError(f"fichier de scénarios introuvable : {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise ScenarioError(f"JSON invalide dans {path} (ligne {exc.lineno}, colonne {exc.colno}) : {exc.msg}") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise ScenarioError(f"lecture impossible de {path} : {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        raise ScenarioError(f"{path} : objet racine attendu avec une liste « results »")

    results, anomalies = [], []
    for number, entry in enumerate(data["results"], start=1):
        try:
            results.append(_parse_entry(entry, default_tz))
        except ValueError as exc:
            anomalies.append(Anomaly(path.name, f"résultat #{number}", str(exc), "INVALID_SCENARIO"))
    return results, anomalies


def run_simulation(machines: list[Machine], scenarios: list[SupervisionResult]) -> SupervisionReport:
    """Associe chaque service de l'inventaire à son résultat et calcule les bilans."""
    report = SupervisionReport()
    expected = {(machine.machine_id, service.port) for machine in machines for service in machine.services}

    # 1. Regrouper les résultats par (machine, port) et signaler les cibles inconnues.
    by_target: dict[tuple[str, int], list[SupervisionResult]] = {}
    for result in scenarios:
        target = (result.machine_id, result.port)
        if target not in expected:
            report.anomalies.append(Anomaly(
                "scénario", f"{result.machine_id}:{result.port}",
                "machine ou port absent de l'inventaire : résultat ignoré", "UNKNOWN_TARGET"))
            continue
        by_target.setdefault(target, []).append(result)

    # 2. Pour chaque service de l'inventaire, choisir le résultat retenu.
    for machine in machines:
        counts = report.per_machine.setdefault(machine.machine_id, StatusCounts())
        for service in machine.services:
            candidates = by_target.get((machine.machine_id, service.port), [])
            if not candidates:
                chosen = SupervisionResult(machine.machine_id, service.port, None, ServiceStatus.ERROR,
                                           service.name, "aucun résultat dans le scénario")
                report.anomalies.append(Anomaly(
                    "scénario", f"{machine.machine_id}:{service.port}",
                    "aucun résultat pour ce service : statut ERROR", "MISSING_SCENARIO"))
            else:
                chosen = _choose(candidates, report.anomalies)
                chosen = SupervisionResult(chosen.machine_id, chosen.port, chosen.timestamp, chosen.status,
                                           service.name, chosen.detail)
            report.results.append(chosen)
            _count(counts, chosen.status)
            _count(report.overall, chosen.status)
    return report


# --------------------------------------------------------------------------
# Fonctions internes
# --------------------------------------------------------------------------


def _parse_entry(entry: object, default_tz: tzinfo) -> SupervisionResult:
    """Convertit une entrée JSON ; lève ValueError avec un message clair si elle est invalide."""
    if not isinstance(entry, dict):
        raise ValueError("objet attendu")
    machine_id = entry.get("machine_id")
    if not isinstance(machine_id, str) or not machine_id.strip():
        raise ValueError("machine_id manquant")
    port = entry.get("port")
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        raise ValueError(f"port invalide : {port}")
    try:
        status = ServiceStatus(str(entry.get("status")).upper())
    except ValueError:
        raise ValueError(f"statut inconnu : {entry.get('status')} (UP, DOWN ou ERROR)") from None
    try:
        timestamp = datetime.fromisoformat(str(entry.get("timestamp")))
    except ValueError:
        raise ValueError(f"date invalide : {entry.get('timestamp')}") from None
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=default_tz)
    detail = entry.get("detail") or ""
    return SupervisionResult(machine_id.strip(), port, timestamp, status, None, str(detail))


def _choose(candidates: list[SupervisionResult], anomalies: list[Anomaly]) -> SupervisionResult:
    """Le plus récent ; à égalité de date, le plus défavorable (signalé comme conflit)."""
    latest_time = max(result.timestamp for result in candidates)
    latest = [result for result in candidates if result.timestamp == latest_time]
    chosen = max(latest, key=lambda result: STATUS_SEVERITY[result.status])
    if len({result.status for result in latest}) > 1:
        anomalies.append(Anomaly(
            "scénario", f"{chosen.machine_id}:{chosen.port}",
            f"résultats contradictoires à {latest_time.isoformat()} : {chosen.status.value} retenu",
            "CONFLICTING_RESULTS"))
    return chosen


def _count(counts: StatusCounts, status: ServiceStatus) -> None:
    if status is ServiceStatus.UP:
        counts.up += 1
    elif status is ServiceStatus.DOWN:
        counts.down += 1
    else:
        counts.error += 1
