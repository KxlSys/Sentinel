"""Couche « services » de l'interface web : appelle le moteur de ``src/`` pour le jeu actif.

Aucun calcul métier n'est refait ici : inventaire, supervision, analyse SSH, alertes, incidents
et rapports viennent des modules existants. Ce fichier ajoute :
- les EXÉCUTIONS horodatées (supervision, analyse) enregistrées dans le dossier du jeu, pour
  afficher la « dernière exécution », son évolution et repérer un résultat devenu obsolète ;
- la mise en forme des chiffres pour les graphiques (pourcentages, segments d'anneau, colonnes).
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from src import incidents as inc
from src import inventory, logs, rapports, supervision
from src.exceptions import SentinelError
from src.models import IncidentStatus, LogParseResult, ServiceStatus, Severity

from .jeux import JeuActif, empreinte_fichiers
from .stockage import VERROU, ecrire_json, lire_json

MAX_EXECUTIONS = 50
SEVERITY_ORDER = [s.value for s in Severity]


def _maintenant() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _fichier(jeu: JeuActif, nom: str) -> Path:
    return jeu.config.alerts_path.parent / nom


# --------------------------------------------------------------------------
# Lectures directes (toujours le contenu actuel des fichiers)
# --------------------------------------------------------------------------


def load_inventory(config):
    return inventory.load_inventory(config.inventory_path, config.default_timeout_seconds)


def load_supervision(config):
    machines = load_inventory(config).machines
    scenarios, anomalies = supervision.load_scenarios(config.scenario_path, config.default_timezone)
    report = supervision.run_simulation(machines, scenarios)
    return report, anomalies + report.anomalies


def parse_logs(config) -> LogParseResult:
    year = config.default_year or datetime.now(timezone.utc).year
    return logs.parse_files(list(config.log_paths), year, config.default_timezone)


def detect(config, result: LogParseResult):
    return logs.detect_r1(result.events, config.r1) + logs.detect_r2(result.events, config.r2)


# --------------------------------------------------------------------------
# Supervision à la demande (résultat horodaté)
# --------------------------------------------------------------------------


def lancer_supervision(jeu: JeuActif) -> dict:
    """Exécute la supervision simulée avec le scénario actif et enregistre le résultat horodaté."""
    cfg = jeu.config
    report, anomalies = load_supervision(cfg)
    total = report.overall
    instantane = {
        "date": _maintenant(),
        "empreinte": empreinte_fichiers([cfg.inventory_path, cfg.scenario_path]),
        "up": total.up, "down": total.down, "error": total.error, "total": total.total,
        "disponibilite": total.availability_rate,
        "resultats": [{"machine": r.machine_id, "service": r.service_name, "port": r.port, "statut": r.status.value,
                       "date": r.timestamp.isoformat() if r.timestamp else None, "detail": r.detail}
                      for r in report.results],
        "par_machine": {m: {"up": c.up, "down": c.down, "error": c.error, "disponibilite": c.availability_rate}
                        for m, c in report.per_machine.items()},
        "anomalies": [{"code": a.code, "source": a.source, "location": a.location, "reason": a.reason} for a in anomalies],
    }
    with VERROU:
        donnees = lire_json(_fichier(jeu, "supervision.json"), {"version": 1, "executions": []})
        resume = {k: instantane[k] for k in ("date", "up", "down", "error", "total", "disponibilite")}
        donnees["executions"] = (donnees.get("executions", []) + [resume])[-MAX_EXECUTIONS:]
        donnees["derniere"] = instantane
        ecrire_json(donnees, _fichier(jeu, "supervision.json"))
    return instantane


def derniere_supervision(jeu: JeuActif) -> dict | None:
    """Dernière supervision du jeu, avec ``obsolete`` = vrai si l'inventaire ou le scénario a changé depuis."""
    donnees = lire_json(_fichier(jeu, "supervision.json"), {})
    instantane = donnees.get("derniere")
    if not instantane:
        return None
    instantane = dict(instantane)
    instantane["date"] = datetime.fromisoformat(instantane["date"])
    instantane["obsolete"] = instantane["empreinte"] != empreinte_fichiers([jeu.config.inventory_path, jeu.config.scenario_path])
    return instantane


def executions_supervision(jeu: JeuActif) -> list[dict]:
    return lire_json(_fichier(jeu, "supervision.json"), {}).get("executions", [])


# --------------------------------------------------------------------------
# Analyse SSH à la demande, puis enregistrement des alertes
# --------------------------------------------------------------------------


def _seuils(cfg) -> dict:
    return {key: {"enabled": rule.enabled, "failure_threshold": rule.failure_threshold,
                  "window_minutes": rule.window_minutes, "severity": rule.severity.value}
            for key, rule in (("r1", cfg.r1), ("r2", cfg.r2))}


def lancer_analyse(jeu: JeuActif) -> dict:
    """Analyse les journaux actifs et détecte R1 / R2 ; le résultat horodaté est enregistré (les
    alertes ne sont ajoutées à la liste des alertes qu'avec ``enregistrer_alertes``)."""
    cfg = jeu.config
    result = parse_logs(cfg)
    detectees = detect(cfg, result)
    deja = {a.alert_id for a in inc.load_alerts(cfg.alerts_path)}
    stats = logs.compute_failure_stats(result.events)
    analyse = {
        "date": _maintenant(),
        "empreinte": empreinte_fichiers(list(cfg.log_paths)),
        "seuils": _seuils(cfg),
        "lignes": result.total_lines, "evenements": len(result.events), "non_reconnues": len(result.unrecognized),
        "ignorees": result.ignored_lines, "doublons": result.duplicates_ignored,
        "detectees": len(detectees), "deja_enregistrees": sum(1 for a in detectees if a.alert_id in deja),
        "alertes": [inc.alert_to_dict(a) for a in detectees],
        "top_ip": logs.top_failing_ips(result.events, 5),
        "echecs_par_compte": sorted(stats.by_user.items(), key=lambda item: (-item[1], item[0]))[:10],
    }
    with VERROU:
        donnees = lire_json(_fichier(jeu, "analyses.json"), {"version": 1, "executions": []})
        resume = {k: analyse[k] for k in ("date", "evenements", "detectees")}
        donnees["executions"] = (donnees.get("executions", []) + [resume])[-MAX_EXECUTIONS:]
        donnees["derniere"] = analyse
        ecrire_json(donnees, _fichier(jeu, "analyses.json"))
    return analyse


def derniere_analyse(jeu: JeuActif) -> dict | None:
    """Dernière analyse ; ``obsolete`` = vrai si les journaux ou les seuils R1 / R2 ont changé depuis."""
    analyse = lire_json(_fichier(jeu, "analyses.json"), {}).get("derniere")
    if not analyse:
        return None
    analyse = dict(analyse)
    analyse["date"] = datetime.fromisoformat(analyse["date"])
    analyse["obsolete"] = (analyse["empreinte"] != empreinte_fichiers(list(jeu.config.log_paths))
                           or analyse["seuils"] != _seuils(jeu.config))
    return analyse


def executions_analyse(jeu: JeuActif) -> list[dict]:
    return lire_json(_fichier(jeu, "analyses.json"), {}).get("executions", [])


def enregistrer_alertes(jeu: JeuActif) -> tuple[int, int, int]:
    """Ajoute les alertes de la dernière analyse, sans doublon. Renvoie (détectées, nouvelles, total)."""
    analyse = derniere_analyse(jeu)
    if analyse is None:
        raise SentinelError("aucune analyse : lancez d'abord l'analyse des journaux SSH")
    if analyse["obsolete"]:
        raise SentinelError("la dernière analyse est obsolète (journaux ou seuils modifiés) : relancez-la")
    detectees = [inc.alert_from_dict(a) for a in analyse["alertes"]]
    with VERROU:
        fusion, ajoutees = inc.merge_alerts(inc.load_alerts(jeu.config.alerts_path), detectees)
        inc.save_alerts(fusion, jeu.config.alerts_path)
    return len(detectees), ajoutees, len(fusion)


# --------------------------------------------------------------------------
# Rapports
# --------------------------------------------------------------------------


def generer_rapports(jeu: JeuActif) -> list[Path]:
    """Écrit les trois rapports du jeu actif (mêmes fonctions que la commande « report »)."""
    cfg = jeu.config
    inv = load_inventory(cfg)
    report, sup_anomalies = load_supervision(cfg)
    log_result = parse_logs(cfg)
    alerts = inc.load_alerts(cfg.alerts_path)
    incidents = inc.load_incidents(cfg.incidents_path)
    anomalies = inv.anomalies + sup_anomalies + log_result.unrecognized
    folder = cfg.reports_dir
    summary = rapports.build_text_summary(report, log_result, alerts, incidents, anomalies)
    with VERROU:
        return [
            rapports.export_supervision_csv(report, folder / "supervision.csv"),
            rapports.export_alerts_incidents_json(alerts, incidents, folder / "alertes-incidents.json"),
            rapports.export_text_summary(summary, folder / "resume.txt"),
        ]


# --------------------------------------------------------------------------
# Indicateurs du tableau de bord (valeurs calculées ou enregistrées, jamais inventées)
# --------------------------------------------------------------------------


def indicateurs(jeu: JeuActif) -> dict:
    cfg = jeu.config
    inv = load_inventory(cfg)
    incidents = inc.load_incidents(cfg.incidents_path)
    alerts = inc.load_alerts(cfg.alerts_path)
    sup = derniere_supervision(jeu)
    ana = derniere_analyse(jeu)
    counts = incident_counts(incidents)
    return {"machines": len(inv.machines), "anomalies_inventaire": len(inv.anomalies), "supervision": sup,
            "analyse": ana, "alertes": alerts, "incidents": incidents, "incident_counts": counts,
            "non_resolus": counts["OPEN"] + counts["IN_PROGRESS"]}


# --------------------------------------------------------------------------
# Aides pour les graphiques (SVG générés côté serveur, sans bibliothèque JavaScript)
# --------------------------------------------------------------------------


def bars(items, tone: str = "cyan") -> list[dict]:
    """Barres horizontales : largeur en % de la plus grande valeur (0 si aucune donnée)."""
    items = [tuple(item) for item in items]
    biggest = max((value for _, value in items), default=0)
    return [{"label": label, "value": value, "tone": tone,
             "width": round(value * 100 / biggest, 1) if biggest else 0} for label, value in items]


def donut(segments: list[tuple[str, int, str]]) -> dict:
    """Anneau SVG : cercle de circonférence 100 (r = 15.9155), un segment par valeur."""
    total = sum(value for _, value, _ in segments)
    parts, start = [], 0.0
    for label, value, tone in segments:
        share = value * 100 / total if total else 0
        parts.append({"label": label, "value": value, "tone": tone, "percent": round(share),
                      "dash": f"{share:.3f} {100 - share:.3f}", "offset": f"{25 - start:.3f}"})
        start += share
    return {"total": total, "segments": parts}


def status_donut(up: int, down: int, error: int) -> dict:
    return donut([("UP", up, "up"), ("DOWN", down, "down"), ("ERROR", error, "error")])


def colonnes(executions: list[dict], champs: list[tuple[str, str]], limite: int = 12) -> dict:
    """Colonnes empilées (SVG) pour les dernières exécutions : hauteur relative au maximum.

    ``champs`` : [(clé, teinte)], ex. [("up", "up"), ("down", "down"), ("error", "error")].
    """
    dernieres = executions[-limite:]
    maximum = max((sum(e.get(c, 0) for c, _ in champs) for e in dernieres), default=0)
    sortie = []
    for i, e in enumerate(dernieres):
        y, segments = 100.0, []
        for cle, teinte in champs:
            hauteur = e.get(cle, 0) * 100 / maximum if maximum else 0
            y -= hauteur
            segments.append({"y": round(y, 2), "h": round(hauteur, 2), "teinte": teinte, "valeur": e.get(cle, 0), "cle": cle})
        sortie.append({"x": i, "date": datetime.fromisoformat(e["date"]), "segments": segments,
                       "total": sum(e.get(c, 0) for c, _ in champs)})
    return {"colonnes": sortie, "maximum": maximum, "n": len(dernieres), "places": limite}


def incident_counts(incidents) -> dict[str, int]:
    counts = Counter(i.status.value for i in incidents)
    return {status.value: counts.get(status.value, 0) for status in IncidentStatus}


def severity_counts(alerts) -> list[tuple[str, int]]:
    counts = Counter(a.severity.value for a in alerts)
    return [(severity, counts[severity]) for severity in SEVERITY_ORDER if counts[severity]]


def down_services(resultats: list[dict]) -> list[dict]:
    return [r for r in resultats if r["statut"] != ServiceStatus.UP.value]
