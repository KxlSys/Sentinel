"""Couche « services » de l'interface web : appelle le moteur de ``src/`` et prépare les données des pages.

Aucun calcul métier n'est refait ici : inventaire, supervision, analyse SSH, alertes, incidents et
rapports viennent des modules existants. Ce fichier ajoute seulement :
- la configuration web (``config.web.json``) et les réglages R1 / R2 modifiés depuis l'interface,
  enregistrés à part dans ``out/web/parametres.json`` (aucun fichier suivi par Git n'est modifié) ;
- la mise en forme des chiffres pour les graphiques (pourcentages, segments d'anneau).
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from src import incidents as inc
from src import inventory, logs, rapports, supervision
from src.config import AppConfig, parse_config
from src.exceptions import ConfigError
from src.models import Alert, IncidentStatus, LogParseResult, ServiceStatus, Severity

RULE_KEYS = ("r1", "r2")
SEVERITY_ORDER = [s.value for s in Severity]


# --------------------------------------------------------------------------
# Configuration : config.web.json + réglages R1 / R2 enregistrés par l'interface
# --------------------------------------------------------------------------


def settings_path(config: AppConfig) -> Path:
    """Fichier des réglages modifiés depuis l'interface, à côté des données web."""
    return config.alerts_path.parent / "parametres.json"


def load_web_config(config_path: Path) -> AppConfig:
    """Charge la configuration web et applique les réglages R1 / R2 enregistrés par l'interface."""
    try:
        data = json.loads(Path(config_path).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise ConfigError(f"fichier de configuration introuvable : {config_path}") from None
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigError(f"configuration illisible ({config_path}) : {exc}") from exc
    base = parse_config(data, base_dir=Path(config_path).parent, config_path=Path(config_path))
    overrides = _read_overrides(settings_path(base))
    if overrides:
        for key in RULE_KEYS:
            data["detection"][key].update(overrides.get(key, {}))
        base = parse_config(data, base_dir=Path(config_path).parent, config_path=Path(config_path))
    return base


def save_rule_settings(config_path: Path, rules: dict[str, dict]) -> AppConfig:
    """Valide les nouveaux réglages avec le validateur de config.json, puis les enregistre (écriture atomique).

    Erreur : ``ConfigError`` (valeur hors limites, type incorrect) ; rien n'est alors enregistré.
    """
    data = json.loads(Path(config_path).read_text(encoding="utf-8-sig"))
    for key in RULE_KEYS:
        data["detection"][key].update(rules[key])
    config = parse_config(data, base_dir=Path(config_path).parent, config_path=Path(config_path))
    inc.write_json_atomic({"version": 1, **rules}, settings_path(config))
    return config


def _read_overrides(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigError(f"réglages web illisibles ({path}) : {exc} — le fichier n'a pas été modifié") from exc
    return {key: data[key] for key in RULE_KEYS if isinstance(data.get(key), dict)}


# --------------------------------------------------------------------------
# Données des pages (lecture seule)
# --------------------------------------------------------------------------


def load_inventory(config: AppConfig):
    return inventory.load_inventory(config.inventory_path, config.default_timeout_seconds)


def load_supervision(config: AppConfig):
    """Bilan de supervision simulée et anomalies (scénario + rapprochement avec l'inventaire)."""
    machines = load_inventory(config).machines
    scenarios, anomalies = supervision.load_scenarios(config.scenario_path, config.default_timezone)
    report = supervision.run_simulation(machines, scenarios)
    return report, anomalies + report.anomalies


def parse_logs(config: AppConfig) -> LogParseResult:
    year = config.default_year or datetime.now(timezone.utc).year
    return logs.parse_files(list(config.log_paths), year, config.default_timezone)


def detect(config: AppConfig, result: LogParseResult) -> list[Alert]:
    return logs.detect_r1(result.events, config.r1) + logs.detect_r2(result.events, config.r2)


@dataclass
class AnalysisOutcome:
    detected: int
    added: int
    total: int


def run_analysis(config: AppConfig) -> AnalysisOutcome:
    """Analyse les journaux et enregistre les nouvelles alertes sans doublon (même règle que la CLI)."""
    detected = detect(config, parse_logs(config))
    merged, added = inc.merge_alerts(inc.load_alerts(config.alerts_path), detected)
    inc.save_alerts(merged, config.alerts_path)
    return AnalysisOutcome(len(detected), added, len(merged))


def generate_reports(config: AppConfig) -> list[Path]:
    """Écrit les trois rapports dans le dossier web (mêmes fonctions que la commande « report »)."""
    inv = load_inventory(config)
    report, sup_anomalies = load_supervision(config)
    log_result = parse_logs(config)
    alerts = inc.load_alerts(config.alerts_path)
    incidents = inc.load_incidents(config.incidents_path)
    anomalies = inv.anomalies + sup_anomalies + log_result.unrecognized
    folder = config.reports_dir
    summary = rapports.build_text_summary(report, log_result, alerts, incidents, anomalies)
    return [
        rapports.export_supervision_csv(report, folder / "supervision.csv"),
        rapports.export_alerts_incidents_json(alerts, incidents, folder / "alertes-incidents.json"),
        rapports.export_text_summary(summary, folder / "resume.txt"),
    ]


# --------------------------------------------------------------------------
# Aides pour les graphiques (SVG générés côté serveur, sans bibliothèque JavaScript)
# --------------------------------------------------------------------------


def bars(items: list[tuple[str, int]], tone: str = "cyan") -> list[dict]:
    """Barres horizontales : largeur en % de la plus grande valeur (0 si aucune donnée)."""
    biggest = max((value for _, value in items), default=0)
    return [{"label": label, "value": value, "tone": tone,
             "width": round(value * 100 / biggest, 1) if biggest else 0} for label, value in items]


def donut(segments: list[tuple[str, int, str]]) -> dict:
    """Anneau SVG : cercle de circonférence 100 (r = 15.9155), un segment par valeur.

    Chaque segment reçoit ``dash`` (« longueur reste ») et ``offset`` pour l'attribut
    ``stroke-dashoffset`` ; les pourcentages sont calculés sur le total réel.
    """
    total = sum(value for _, value, _ in segments)
    parts, start = [], 0.0
    for label, value, tone in segments:
        share = value * 100 / total if total else 0
        parts.append({"label": label, "value": value, "tone": tone, "percent": round(share),
                      "dash": f"{share:.3f} {100 - share:.3f}", "offset": f"{25 - start:.3f}"})
        start += share
    return {"total": total, "segments": parts}


def status_donut(counts) -> dict:
    return donut([("UP", counts.up, "up"), ("DOWN", counts.down, "down"), ("ERROR", counts.error, "error")])


def incident_counts(incidents) -> dict[str, int]:
    counts = Counter(i.status.value for i in incidents)
    return {status.value: counts.get(status.value, 0) for status in IncidentStatus}


def severity_counts(alerts) -> list[tuple[str, int]]:
    counts = Counter(a.severity.value for a in alerts)
    return [(severity, counts[severity]) for severity in SEVERITY_ORDER if counts[severity]]


def down_services(report) -> list:
    return [r for r in report.results if r.status is not ServiceStatus.UP]
