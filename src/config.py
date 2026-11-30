"""Chargement et validation de la configuration (config.json).

Responsabilité : lire le fichier JSON, vérifier chaque valeur (type, bornes)
et produire un objet ``AppConfig`` immuable. Aucun autre module ne lit
config.json directement : ils reçoivent les valeurs dont ils ont besoin
(chemins, ``RuleConfig``...) en paramètre.

Résolution des chemins : un chemin relatif est résolu par rapport au
RÉPERTOIRE DU FICHIER DE CONFIGURATION (et non au répertoire courant), pour
obtenir le même résultat quel que soit l'endroit d'où l'on lance le programme.
Un chemin absolu est accepté tel quel, mais n'est jamais imposé.

Toute erreur lève ``ConfigError`` avec un message indiquant la clé fautive,
par exemple : ``detection.r1.failure_threshold : entier attendu, reçu "cinq"``.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import timedelta, timezone, tzinfo
from pathlib import Path
from typing import Any

from .exceptions import ConfigError
from .models import RuleConfig, Severity

#: Modes de supervision acceptés. Seul le mode simulation est prévu pour le
#: socle obligatoire ; un mode « tcp » éventuel sera ajouté plus tard.
SUPPORTED_SUPERVISION_MODES = ("simulation",)

# Bornes de validation. Ce sont des garde-fous techniques (valeurs absurdes),
# PAS des seuils métier : les seuils métier sont dans config.json.
MIN_THRESHOLD, MAX_THRESHOLD = 1, 10_000
MIN_WINDOW_MINUTES, MAX_WINDOW_MINUTES = 1, 1_440  # 1 minute à 24 heures
MIN_TIMEOUT_SECONDS, MAX_TIMEOUT_SECONDS = 0.1, 300.0
MIN_YEAR, MAX_YEAR = 1970, 2100
MAX_UTC_OFFSET_MINUTES = 14 * 60  # au plus ±14:00 (décalages réels : de -12:00 à +14:00)
MAX_DISPLAYED_ANOMALIES = 10_000
#: Nombre d'anomalies détaillées en console si ``display.max_anomalies`` est absent (INT-20).
DEFAULT_MAX_ANOMALIES = 20

_OFFSET_PATTERN = re.compile(r"^([+-])(\d{2}):(\d{2})$")


@dataclass(frozen=True)
class AppConfig:
    """Configuration validée. Tous les chemins sont absolus (déjà résolus)."""

    config_path: Path
    base_dir: Path
    inventory_path: Path
    supervision_mode: str
    scenario_path: Path
    default_timeout_seconds: float
    log_paths: tuple[Path, ...]
    default_timezone: tzinfo
    default_year: int | None
    r1: RuleConfig
    r2: RuleConfig
    incidents_path: Path
    alerts_path: Path
    reports_dir: Path
    max_console_anomalies: int = DEFAULT_MAX_ANOMALIES  # présentation seulement (INT-20)


# --------------------------------------------------------------------------
# API publique
# --------------------------------------------------------------------------


def load_config(path: str | Path) -> AppConfig:
    """Charge et valide le fichier de configuration.

    Entrée  : chemin du fichier JSON (relatif au répertoire courant ou absolu).
    Sortie  : ``AppConfig`` validée.
    Erreurs : ``ConfigError`` si le fichier est introuvable, illisible,
              n'est pas du JSON valide, ou contient une valeur incorrecte.
    """
    config_path = Path(path).expanduser().resolve()
    if not config_path.is_file():
        raise ConfigError(f"fichier de configuration introuvable : {config_path}")
    try:
        # "utf-8-sig" accepte aussi un fichier enregistré avec une marque BOM
        # (Bloc-notes Windows, PowerShell 5) : anomalie ANO-P0-002.
        text = config_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise ConfigError(f"lecture impossible de {config_path} : {exc}") from exc
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ConfigError(
            f"JSON invalide dans {config_path} (ligne {exc.lineno}, colonne {exc.colno}) : {exc.msg}"
        ) from exc
    return parse_config(data, base_dir=config_path.parent, config_path=config_path)


def parse_config(data: Any, base_dir: Path, config_path: Path | None = None) -> AppConfig:
    """Valide un dictionnaire de configuration déjà décodé.

    Séparée de ``load_config`` pour pouvoir être testée sans fichier.
    """
    root = _require_dict(data, "(racine)")
    base_dir = Path(base_dir).resolve()

    inventory = _require_dict(_get(root, "inventory", "(racine)"), "inventory")
    supervision = _require_dict(_get(root, "supervision", "(racine)"), "supervision")
    logs = _require_dict(_get(root, "logs", "(racine)"), "logs")
    detection = _require_dict(_get(root, "detection", "(racine)"), "detection")
    storage = _require_dict(_get(root, "storage", "(racine)"), "storage")
    reports = _require_dict(_get(root, "reports", "(racine)"), "reports")

    mode = _require_str(_get(supervision, "mode", "supervision"), "supervision.mode")
    if mode not in SUPPORTED_SUPERVISION_MODES:
        raise ConfigError(
            f"supervision.mode : valeur \"{mode}\" non prise en charge "
            f"(valeurs acceptées : {', '.join(SUPPORTED_SUPERVISION_MODES)})"
        )

    raw_log_paths = _get(logs, "paths", "logs")
    if not isinstance(raw_log_paths, list) or not raw_log_paths:
        raise ConfigError("logs.paths : liste non vide de chemins attendue")
    log_paths = tuple(
        _resolve_path(raw, f"logs.paths[{i}]", base_dir) for i, raw in enumerate(raw_log_paths)
    )

    default_year = logs.get("default_year")
    if default_year is not None:
        default_year = _require_int(default_year, "logs.default_year", MIN_YEAR, MAX_YEAR)

    # Section facultative : absente -> valeurs par défaut.
    display = _require_dict(root.get("display", {}), "display")
    max_anomalies = display.get("max_anomalies", DEFAULT_MAX_ANOMALIES)
    max_anomalies = _require_int(max_anomalies, "display.max_anomalies", 0, MAX_DISPLAYED_ANOMALIES)

    return AppConfig(
        config_path=config_path if config_path is not None else base_dir / "config.json",
        base_dir=base_dir,
        inventory_path=_resolve_path(_get(inventory, "path", "inventory"), "inventory.path", base_dir),
        supervision_mode=mode,
        scenario_path=_resolve_path(
            _get(supervision, "scenario_path", "supervision"), "supervision.scenario_path", base_dir
        ),
        default_timeout_seconds=_require_number(
            _get(supervision, "default_timeout_seconds", "supervision"),
            "supervision.default_timeout_seconds",
            MIN_TIMEOUT_SECONDS,
            MAX_TIMEOUT_SECONDS,
        ),
        log_paths=log_paths,
        default_timezone=parse_timezone(
            _require_str(_get(logs, "default_timezone", "logs"), "logs.default_timezone"),
            "logs.default_timezone",
        ),
        default_year=default_year,
        r1=_parse_rule(_get(detection, "r1", "detection"), "detection.r1"),
        r2=_parse_rule(_get(detection, "r2", "detection"), "detection.r2"),
        incidents_path=_resolve_path(
            _get(storage, "incidents_path", "storage"), "storage.incidents_path", base_dir
        ),
        alerts_path=_resolve_path(_get(storage, "alerts_path", "storage"), "storage.alerts_path", base_dir),
        reports_dir=_resolve_path(
            _get(reports, "output_directory", "reports"), "reports.output_directory", base_dir
        ),
        max_console_anomalies=max_anomalies,
    )


def parse_timezone(value: str, key: str = "fuseau") -> tzinfo:
    """Convertit "UTC" (ou "Z") ou un décalage "+HH:MM" / "-HH:MM" en ``tzinfo``.

    Les noms IANA (ex. "Europe/Paris") ne sont volontairement pas acceptés :
    sous Windows, ``zoneinfo`` exige le paquet externe ``tzdata``.
    """
    if value.upper() in ("UTC", "Z"):
        return timezone.utc
    match = _OFFSET_PATTERN.match(value)
    if match:
        sign, hours, minutes = match.group(1), int(match.group(2)), int(match.group(3))
        if minutes < 60 and hours * 60 + minutes <= MAX_UTC_OFFSET_MINUTES:
            delta = timedelta(hours=hours, minutes=minutes)
            return timezone(-delta if sign == "-" else delta)
    raise ConfigError(
        f"{key} : fuseau \"{value}\" non reconnu (attendu \"UTC\" ou un décalage comme \"+01:00\")"
    )


# --------------------------------------------------------------------------
# Fonctions internes de validation
# --------------------------------------------------------------------------


def _get(section: dict[str, Any], key: str, section_name: str) -> Any:
    if key not in section:
        prefix = "" if section_name == "(racine)" else f"{section_name}."
        raise ConfigError(f"{prefix}{key} : clé obligatoire manquante")
    return section[key]


def _require_dict(value: Any, key: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ConfigError(f"{key} : objet JSON attendu, reçu {_describe(value)}")
    return value


def _require_str(value: Any, key: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{key} : chaîne non vide attendue, reçu {_describe(value)}")
    return value.strip()


def _require_bool(value: Any, key: str) -> bool:
    if not isinstance(value, bool):
        raise ConfigError(f"{key} : booléen (true/false) attendu, reçu {_describe(value)}")
    return value


def _require_int(value: Any, key: str, minimum: int, maximum: int) -> int:
    # bool est une sous-classe de int en Python : on l'exclut explicitement.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError(f"{key} : entier attendu, reçu {_describe(value)}")
    if not minimum <= value <= maximum:
        raise ConfigError(f"{key} : valeur {value} hors limites (attendu entre {minimum} et {maximum})")
    return value


def _require_number(value: Any, key: str, minimum: float, maximum: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"{key} : nombre attendu, reçu {_describe(value)}")
    if not minimum <= value <= maximum:
        raise ConfigError(f"{key} : valeur {value} hors limites (attendu entre {minimum} et {maximum})")
    return float(value)


def _resolve_path(value: Any, key: str, base_dir: Path) -> Path:
    raw = _require_str(value, key)
    # Un caractère de contrôle (ex. NUL) ferait échouer plus tard l'ouverture du
    # fichier avec une erreur non maîtrisée : on le refuse ici (ANO-P0-003).
    if any(ord(char) < 32 for char in raw):
        raise ConfigError(f"{key} : le chemin contient un caractère de contrôle interdit")
    candidate = Path(raw).expanduser()
    if not candidate.is_absolute():
        candidate = base_dir / candidate
    return candidate.resolve()


def _parse_rule(value: Any, key: str) -> RuleConfig:
    rule = _require_dict(value, key)
    severity_raw = _require_str(_get(rule, "severity", key), f"{key}.severity").upper()
    try:
        severity = Severity(severity_raw)
    except ValueError:
        accepted = ", ".join(s.value for s in Severity)
        raise ConfigError(
            f"{key}.severity : valeur \"{severity_raw}\" inconnue (valeurs acceptées : {accepted})"
        ) from None
    return RuleConfig(
        enabled=_require_bool(_get(rule, "enabled", key), f"{key}.enabled"),
        failure_threshold=_require_int(
            _get(rule, "failure_threshold", key), f"{key}.failure_threshold", MIN_THRESHOLD, MAX_THRESHOLD
        ),
        window_minutes=_require_int(
            _get(rule, "window_minutes", key), f"{key}.window_minutes", MIN_WINDOW_MINUTES, MAX_WINDOW_MINUTES
        ),
        severity=severity,
    )


def _describe(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "booléen"
    if isinstance(value, str):
        return f"\"{value}\""
    if isinstance(value, (int, float)):
        return f"nombre {value}"
    if isinstance(value, list):
        return "liste"
    if isinstance(value, dict):
        return "objet"
    return type(value).__name__
