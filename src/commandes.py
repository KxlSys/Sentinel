"""Traitements des 5 fonctionnalités, appelés par le menu ET par les commandes.

C'est la couche « interface » : elle charge les données avec les modules métier
(inventory, supervision, logs, incidents, rapports), puis AFFICHE les résultats.
C'est le seul module de src/ autorisé à utiliser print() et input().

Chaque traitement a la même forme :
    run_xxx(config, options, out) -> code de sortie
- ``config``  : configuration validée (config.json) ;
- ``options`` : options de la ligne de commande ou du menu ;
- ``out``     : où écrire (la console, ou un tampon pendant les tests).
Les erreurs prévues (fichier absent, JSON invalide...) sont levées sous forme
de ``SentinelError`` : main.py les affiche proprement (code de sortie 1).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import TextIO

from . import incidents as inc
from . import inventory, logs, rapports, supervision
from .affichage import (format_anomalies, format_severity, format_status, format_table, heading, key_values,
                        style, success)
from .config import AppConfig
from .exceptions import AlertNotFoundError, InvalidTransitionError, SentinelError
from .models import ALLOWED_TRANSITIONS, Alert, Environment, Incident, IncidentStatus, LogParseResult

EXIT_OK = 0
EXIT_ERROR = 1


@dataclass(frozen=True)
class RunOptions:
    """Options transmises à un traitement (communes au menu et aux commandes)."""

    environment: Environment | None = None     # inventory --environment
    color: bool = False
    interactive: bool = False                  # True dans le menu : sous-menu des incidents
    input_func: Callable[[str], str] = field(default=input, repr=False)
    show: str | None = None                    # incidents --show INC-0001
    convert: str | None = None                 # incidents --convert R1-...
    status: tuple[str, str] | None = None      # incidents --status INC-0001 IN_PROGRESS
    comment: str = ""                          # incidents --comment "..."


def now() -> datetime:
    return datetime.now(timezone.utc)


# ==========================================================================
# 1. Inventaire
# ==========================================================================


def run_inventory(config: AppConfig, options: RunOptions, out: TextIO) -> int:
    result = inventory.load_inventory(config.inventory_path, config.default_timeout_seconds)
    machines = result.machines
    title = f"Inventaire : {config.inventory_path.name}"
    if options.environment:
        machines = inventory.filter_by_environment(machines, options.environment)
        title += f" (environnement : {options.environment.value})"
    print(heading(title, options.color), file=out)
    if not result.machines:
        print("Inventaire vide : aucune machine valide.", file=out)
    rows = [[m.machine_id, m.name, m.ip, m.environment.value, ", ".join(f"{s.name}:{s.port}" for s in m.services)]
            for m in machines]
    print(format_table(["Machine", "Nom", "Adresse IP", "Environnement", "Services"], rows,
                       color=options.color), file=out)
    print(file=out)
    print(key_values([("Machines valides", len(result.machines)), ("Machines affichées", len(machines)),
                      ("Services à superviser", sum(len(m.services) for m in machines)),
                      ("Anomalies", len(result.anomalies))], options.color), file=out)
    print(format_anomalies(result.anomalies, config.max_console_anomalies), file=out)
    return EXIT_OK


# ==========================================================================
# 2. Supervision simulée
# ==========================================================================


def run_supervision(config: AppConfig, options: RunOptions, out: TextIO) -> int:
    report, anomalies = _supervise(config)
    print(heading("Supervision simulée (aucun accès réseau)", options.color), file=out)
    rows = [[r.machine_id, r.service_name, r.port, format_status(r.status, options.color),
             r.timestamp.strftime("%Y-%m-%d %H:%M:%S") if r.timestamp else "-", r.detail]
            for r in report.results]
    print(format_table(["Machine", "Service", "Port", "Statut", "Date", "Détail"], rows,
                       color=options.color), file=out)

    print(heading("Bilan par machine", options.color), file=out)
    rows = [[machine_id, c.up, c.down, c.error, _percent(c.availability_rate)]
            for machine_id, c in report.per_machine.items()]
    print(format_table(["Machine", "UP", "DOWN", "ERROR", "Disponibilité"], rows, color=options.color), file=out)
    total = report.overall
    print(heading("Bilan global", options.color), file=out)
    print(key_values([("Services contrôlés", total.total), ("UP", total.up), ("DOWN", total.down),
                      ("ERROR", total.error), ("Disponibilité", _percent(total.availability_rate))],
                     options.color), file=out)
    print(format_anomalies(anomalies, config.max_console_anomalies), file=out)
    return EXIT_OK


def _supervise(config: AppConfig):
    """Charge inventaire + scénarios et lance la simulation. Renvoie (bilan, anomalies)."""
    machines = inventory.load_inventory(config.inventory_path, config.default_timeout_seconds).machines
    scenarios, anomalies = supervision.load_scenarios(config.scenario_path, config.default_timezone)
    report = supervision.run_simulation(machines, scenarios)
    return report, anomalies + report.anomalies


def _percent(rate: float | None) -> str:
    return "n/a" if rate is None else f"{rate:.0%}"


# ==========================================================================
# 3. Analyse des journaux SSH et détection R1 / R2
# ==========================================================================


def run_analyze(config: AppConfig, options: RunOptions, out: TextIO) -> int:
    result = _parse_logs(config)
    detected = logs.detect_r1(result.events, config.r1) + logs.detect_r2(result.events, config.r2)

    known = inc.load_alerts(config.alerts_path)
    merged, added = inc.merge_alerts(known, detected)
    inc.save_alerts(merged, config.alerts_path)

    print(heading("Analyse des journaux SSH", options.color), file=out)
    print(key_values([("Fichiers analysés", len(result.files_read)), ("Lignes lues", result.total_lines),
                      ("Événements reconnus", len(result.events)), ("Lignes non reconnues", len(result.unrecognized)),
                      ("Lignes « Invalid user » ignorées", result.ignored_lines),
                      ("Doublons écartés", result.duplicates_ignored)], options.color), file=out)

    stats = logs.compute_failure_stats(result.events)
    print(heading("Top 3 des IP suspectes (échecs)", options.color), file=out)
    print(format_table(["IP", "Échecs"], logs.top_failing_ips(result.events, 3), color=options.color), file=out)
    print(heading("Échecs par compte", options.color), file=out)
    print(format_table(["Compte", "Échecs"], sorted(stats.by_user.items(), key=lambda item: (-item[1], item[0])),
                       color=options.color), file=out)

    print(heading(f"Alertes détectées (R1 : {config.r1.failure_threshold} échecs / {config.r1.window_minutes} min, "
                  f"R2 : {config.r2.failure_threshold} échecs / {config.r2.window_minutes} min)", options.color),
          file=out)
    print(_alerts_table(detected, options.color), file=out)
    print(f"\nAlertes détectées dans cette analyse : {len(detected)} — nouvelles alertes enregistrées : {added} "
          f"— total enregistré : {len(merged)}", file=out)
    print(success(f"alertes enregistrées dans {config.alerts_path.name}", options.color), file=out)
    print(format_anomalies(result.unrecognized, config.max_console_anomalies), file=out)
    return EXIT_OK


def _parse_logs(config: AppConfig) -> LogParseResult:
    year = config.default_year or now().year
    return logs.parse_files(list(config.log_paths), year, config.default_timezone)


def _alerts_table(alerts: list[Alert], color: bool) -> str:
    rows = [[a.alert_id, a.rule, format_severity(a.severity, color), a.ip, a.user or "-",
             a.timestamp.strftime("%Y-%m-%d %H:%M:%S")] for a in alerts]
    return format_table(["Alerte", "Règle", "Gravité", "IP", "Compte", "Date"], rows, "(aucune alerte)", color)


# ==========================================================================
# 4. Incidents
# ==========================================================================


def run_incidents(config: AppConfig, options: RunOptions, out: TextIO) -> int:
    alerts = inc.load_alerts(config.alerts_path)
    incidents = inc.load_incidents(config.incidents_path)
    if options.interactive:
        return _incidents_menu(config, alerts, incidents, options, out)
    if options.convert:
        _convert(config, alerts, incidents, options.convert, out, options.color)
    elif options.show:
        print(_incident_detail(inc.get_incident(incidents, _incident_id(options.show)), options.color), file=out)
    elif options.status:
        _change(config, incidents, options.status[0], options.status[1], options.comment, out, options.color)
    else:
        _list_incidents(incidents, alerts, options.color, out)
    return EXIT_OK


def _incidents_menu(config, alerts, incidents, options, out) -> int:
    ask = options.input_func
    while True:
        print(heading("Incidents", options.color), file=out)
        print("1. Lister les incidents et les alertes sans incident\n2. Convertir une alerte en incident\n"
              "3. Ouvrir un incident (détail et historique)\n4. Changer le statut d'un incident\n0. Retour", file=out)
        choice = ask("Votre choix : ").strip()
        try:
            if choice == "0":
                return EXIT_OK
            elif choice == "1":
                _list_incidents(incidents, alerts, options.color, out)
            elif choice == "2":
                _convert(config, alerts, incidents, ask("Identifiant de l'alerte (ou son numéro) : "), out,
                         options.color)
            elif choice == "3":
                incident = inc.get_incident(incidents, _incident_id(ask("Incident : ")))
                print(_incident_detail(incident, options.color), file=out)
            elif choice == "4":
                incident = inc.get_incident(incidents, _incident_id(ask("Incident : ")))
                possible = "/".join(s.value for s in ALLOWED_TRANSITIONS[incident.status]) or "aucun"
                status = ask(f"Nouveau statut ({possible}) : ")
                _change(config, incidents, incident.incident_id, status, ask("Commentaire (facultatif) : "), out,
                        options.color)
            else:
                print(f"Choix invalide : \"{choice}\".", file=out)
        except SentinelError as exc:  # erreur de saisie : message clair, on reste dans le sous-menu
            print(f"{style('Erreur', 'red', options.color)} : {exc}", file=out)


def _list_incidents(incidents: list[Incident], alerts: list[Alert], color: bool, out: TextIO) -> None:
    rows = [[i.incident_id, _status_text(i.status, color), format_severity(i.severity, color),
             i.updated_at.strftime("%Y-%m-%d %H:%M"), i.description[:70]] for i in incidents]
    print(format_table(["Incident", "Statut", "Gravité", "Modifié le", "Description"], rows, "(aucun incident)",
                       color), file=out)
    converted = {i.alert_id for i in incidents}
    pending = [a for a in alerts if a.alert_id not in converted]
    print(f"\nAlertes sans incident : {len(pending)}", file=out)
    rows = [[n, a.alert_id, a.rule, a.ip, a.user or "-", a.timestamp.strftime("%Y-%m-%d %H:%M")]
            for n, a in enumerate(pending, start=1)]
    print(format_table(["N°", "Alerte", "Règle", "IP", "Compte", "Date"], rows, "(aucune)", color), file=out)


def _convert(config, alerts, incidents, alert_ref: str, out: TextIO, color: bool = False) -> None:
    alert = _find_alert(alerts, incidents, alert_ref)
    incident = inc.create_incident_from_alert(incidents, alert, now())
    inc.save_incidents(incidents, config.incidents_path)
    print(success(f"Incident {incident.incident_id} créé (OPEN) à partir de l'alerte {alert.alert_id}.", color),
          file=out)


def _change(config, incidents, incident_ref: str, status_text: str, comment: str, out: TextIO,
            color: bool = False) -> None:
    try:
        status = IncidentStatus(status_text.strip().upper())
    except ValueError:
        raise InvalidTransitionError(f"statut inconnu : {status_text.strip() or '(vide)'} "
                                     "(OPEN, IN_PROGRESS ou RESOLVED)") from None
    incident = inc.change_status(incidents, _incident_id(incident_ref), status, now(), comment.strip())
    inc.save_incidents(incidents, config.incidents_path)
    print(success(f"{incident.incident_id} : statut {incident.status.value} enregistré.", color), file=out)


def _find_alert(alerts: list[Alert], incidents: list[Incident], ref: str) -> Alert:
    """Retrouve une alerte par identifiant, ou par son numéro dans la liste « alertes sans incident »."""
    ref = ref.strip()
    for alert in alerts:
        if alert.alert_id == ref:
            return alert
    converted = {i.alert_id for i in incidents}
    pending = [a for a in alerts if a.alert_id not in converted]
    if ref.isascii() and ref.isdigit() and 1 <= int(ref) <= len(pending):  # « ² » : ANO-AUDIT-002
        return pending[int(ref) - 1]
    raise AlertNotFoundError(f"alerte inconnue : {ref or '(vide)'}")


def _incident_id(ref: str) -> str:
    """Accepte « INC-0003 », « inc-0003 » ou simplement « 3 »."""
    ref = ref.strip()
    return f"INC-{int(ref):04d}" if ref.isascii() and ref.isdigit() else ref


def _incident_detail(incident: Incident, color: bool = False) -> str:
    lines = [heading(f"{incident.incident_id} — {_status_text(incident.status, color)}"
                     f" — gravité {format_severity(incident.severity, color)}", color).lstrip("\n"),
             f"Description : {incident.description}",
             f"Alerte d'origine : {incident.alert_id or '-'}",
             f"Créé le : {incident.created_at:%Y-%m-%d %H:%M:%S} — modifié le : {incident.updated_at:%Y-%m-%d %H:%M:%S}",
             "Historique :"]
    for change in incident.history:
        before = change.from_status.value if change.from_status else "(création)"
        lines.append(f"  {change.changed_at:%Y-%m-%d %H:%M:%S}  {before} -> {change.to_status.value}"
                     + (f"  « {change.comment} »" if change.comment else ""))
    return "\n".join(lines)


def _status_text(status: IncidentStatus, color: bool) -> str:
    colors = {IncidentStatus.OPEN: "red", IncidentStatus.IN_PROGRESS: "yellow", IncidentStatus.RESOLVED: "green"}
    return style(status.value, colors[status], color)


# ==========================================================================
# 5. Rapports
# ==========================================================================


def run_report(config: AppConfig, options: RunOptions, out: TextIO) -> int:
    inventory_result = inventory.load_inventory(config.inventory_path, config.default_timeout_seconds)
    supervision_report, supervision_anomalies = _supervise(config)
    log_result = _parse_logs(config)
    alerts = inc.load_alerts(config.alerts_path)
    incidents = inc.load_incidents(config.incidents_path)
    anomalies = inventory_result.anomalies + supervision_anomalies + log_result.unrecognized

    folder = config.reports_dir
    files = [
        rapports.export_supervision_csv(supervision_report, folder / "supervision.csv"),
        rapports.export_alerts_incidents_json(alerts, incidents, folder / "alertes-incidents.json"),
    ]
    summary = rapports.build_text_summary(supervision_report, log_result, alerts, incidents, anomalies)
    files.append(rapports.export_text_summary(summary, folder / "resume.txt"))

    print(heading("Résumé", options.color), file=out)
    print(rapports.build_text_summary(supervision_report, log_result, alerts, incidents, anomalies,
                                      config.max_console_anomalies), file=out)
    if not alerts:
        print("Remarque : aucune alerte enregistrée — lancez d'abord l'analyse des journaux (menu 3).", file=out)
    print(success(f"{len(files)} rapports exportés dans {folder} :", options.color), file=out)
    for path in files:
        print(f"  - {path.name}", file=out)
    return EXIT_OK
