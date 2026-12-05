"""F1 — Chargement et validation de l'inventaire des machines (JSON ou CSV).

Principe : on lit le fichier, on transforme chaque machine en un dictionnaire
commun (même forme pour JSON et CSV), puis on valide ces dictionnaires avec les
mêmes règles. Une machine ou un service invalide n'arrête pas le traitement :
il est rejeté et une ``Anomaly`` explique pourquoi.

Règles (docs/contracts.md §2, décisions INT-06 à INT-08) :
- champ de machine manquant, IP invalide, environnement inconnu -> machine rejetée ;
- service invalide -> seul ce service est rejeté ;
- machine sans aucun service valide -> machine rejetée ;
- identifiant déjà utilisé par une machine VALIDE -> doublon rejeté.
"""

from __future__ import annotations

import csv
import ipaddress
import json
import math
from pathlib import Path
from typing import Any

from .exceptions import InventoryError
from .models import Anomaly, Environment, InventoryResult, Machine, Service

MACHINE_FIELDS = ("id", "name", "ip", "environment")
CSV_COLUMNS = ("machine_id", "name", "ip", "environment", "service_name", "port", "timeout")


# --------------------------------------------------------------------------
# API publique
# --------------------------------------------------------------------------


def load_inventory(path: Path, default_timeout_seconds: float) -> InventoryResult:
    """Charge un inventaire ``.json`` ou ``.csv`` et renvoie machines valides + anomalies.

    Erreurs : ``InventoryError`` si le fichier est introuvable, illisible,
    n'est pas du JSON valide, a une extension inconnue ou une structure inexploitable.
    """
    path = Path(path)
    if not path.is_file():
        raise InventoryError(f"fichier d'inventaire introuvable : {path}")
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise InventoryError(f"lecture impossible de {path} : {exc}") from exc

    suffix = path.suffix.lower()
    if suffix == ".json":
        records = _records_from_json(text, path)
    elif suffix == ".csv":
        records = _records_from_csv(text, path)
    else:
        raise InventoryError(f"extension « {suffix} » non prise en charge (attendu .json ou .csv) : {path}")
    return _validate(records, path.name, default_timeout_seconds)


def is_valid_ipv4(value: str) -> bool:
    """Indique si ``value`` est une adresse IPv4 valide (ex. "192.0.2.10")."""
    if not isinstance(value, str) or value != value.strip():
        return False
    try:
        ipaddress.IPv4Address(value)
    except ValueError:
        return False
    return True


def filter_by_environment(machines: list[Machine], environment: Environment) -> list[Machine]:
    """Renvoie les machines de l'environnement demandé, dans l'ordre d'origine."""
    return [machine for machine in machines if machine.environment == environment]


# --------------------------------------------------------------------------
# Lecture : JSON et CSV sont convertis vers la même forme
#   (emplacement lisible, dictionnaire de la machine, anomalie de lecture éventuelle)
# --------------------------------------------------------------------------


def _records_from_json(text: str, path: Path) -> list[tuple[str, Any]]:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise InventoryError(
            f"JSON invalide dans {path} (ligne {exc.lineno}, colonne {exc.colno}) : {exc.msg}"
        ) from exc
    if not isinstance(data, dict) or not isinstance(data.get("machines"), list):
        raise InventoryError(f"{path} : objet racine attendu avec une liste « machines »")
    return [(f"machine #{number}", record) for number, record in enumerate(data["machines"], start=1)]


def _records_from_csv(text: str, path: Path) -> list[tuple[str, Any]]:
    reader = csv.DictReader(text.splitlines())
    missing = [column for column in CSV_COLUMNS if column not in (reader.fieldnames or [])]
    if missing:
        raise InventoryError(f"{path} : colonnes manquantes dans l'en-tête : {', '.join(missing)}")

    # Une ligne par service : les lignes qui décrivent la MÊME machine (même identifiant,
    # nom, IP et environnement) sont regroupées. Une ligne avec le même identifiant mais
    # un autre nom / IP / environnement est une AUTRE machine : la validation la traitera
    # comme un doublon d'identifiant, exactement comme en JSON.
    machines: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    for line_number, row in enumerate(reader, start=2):  # ligne 1 = en-tête
        row = {key: (value or "").strip() for key, value in row.items() if key is not None}
        key = (row["machine_id"], row["name"], row["ip"], row["environment"])
        if key not in machines:
            machines[key] = {
                "id": row["machine_id"], "name": row["name"], "ip": row["ip"],
                "environment": row["environment"], "services": [], "_line": line_number,
            }
        machine = machines[key]
        # Ligne sans service (machine déclarée sans service) : les trois colonnes sont vides.
        if row["service_name"] or row["port"] or row["timeout"]:
            machine["services"].append(
                {"name": row["service_name"], "port": row["port"], "timeout": row["timeout"] or None}
            )
    return [(f"ligne {machine.pop('_line')}", machine) for machine in machines.values()]


# --------------------------------------------------------------------------
# Validation (commune aux deux formats)
# --------------------------------------------------------------------------


def _validate(records: list[tuple[str, Any]], source: str, default_timeout: float) -> InventoryResult:
    result = InventoryResult()
    seen_ids: set[str] = set()

    def reject(location: str, code: str, reason: str) -> None:
        result.anomalies.append(Anomaly(source, location, reason, code))

    for location, record in records:
        if not isinstance(record, dict):
            reject(location, "MISSING_FIELD", "enregistrement invalide (objet attendu)")
            continue
        label = f"{location} ({record.get('id') or 'sans identifiant'})"

        # 1. Champs de la machine
        missing = [name for name in MACHINE_FIELDS if not _is_filled(record.get(name))]
        if not isinstance(record.get("services"), list):
            missing.append("services")
        if missing:
            reject(label, "MISSING_FIELD", f"champ(s) manquant(s) ou vide(s) : {', '.join(missing)}")
            continue
        if not is_valid_ipv4(record["ip"]):
            reject(label, "INVALID_IP", f"adresse IPv4 invalide : {record['ip']}")
            continue
        try:
            environment = Environment(record["environment"])
        except ValueError:
            reject(label, "INVALID_ENVIRONMENT", f"environnement inconnu : {record['environment']} (production ou test)")
            continue

        # 2. Services : un service invalide est rejeté seul
        services = []
        for number, raw_service in enumerate(record["services"], start=1):
            service, problem = _parse_service(raw_service, default_timeout)
            if service is None:
                reject(label, "INVALID_SERVICE", f"service #{number} rejeté : {problem}")
            else:
                services.append(service)
        if not services:
            reject(label, "NO_VALID_SERVICE", "aucun service valide : machine rejetée")
            continue

        # 3. Doublon : seule la première occurrence VALIDE est conservée
        machine_id = str(record["id"]).strip()
        if machine_id in seen_ids:
            reject(label, "DUPLICATE_ID", f"identifiant déjà utilisé : {machine_id}")
            continue
        seen_ids.add(machine_id)
        result.machines.append(
            Machine(machine_id, str(record["name"]).strip(), record["ip"], environment, tuple(services))
        )
    return result


def _parse_service(raw: Any, default_timeout: float) -> tuple[Service | None, str]:
    """Renvoie (service, "") si valide, sinon (None, explication)."""
    if not isinstance(raw, dict):
        return None, "objet attendu"
    name = raw.get("name")
    if not _is_filled(name):
        return None, "nom manquant"
    port = _to_int(raw.get("port"))
    if port is None or not 1 <= port <= 65535:
        return None, f"port invalide : {raw.get('port')} (attendu entre 1 et 65535)"
    timeout = raw.get("timeout")
    if timeout in (None, ""):
        timeout = default_timeout
    else:
        timeout = _to_float(timeout)
        if timeout is None or not math.isfinite(timeout) or timeout <= 0:  # refuse aussi NaN et l'infini
            return None, f"délai invalide : {raw.get('timeout')} (nombre > 0 attendu)"
    return Service(str(name).strip(), port, timeout), ""


def _is_filled(value: Any) -> bool:
    return isinstance(value, str) and value.strip() != ""


def _to_int(value: Any) -> int | None:
    """Entier depuis JSON (int) ou CSV (texte). Les booléens et décimaux sont refusés."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    # isascii() : « ² » ou « ٣ » passent isdigit() mais ne sont pas des ports écrits en chiffres
    # 0-9 ; int("²") lèverait ValueError et bloquerait tout l'inventaire (ANO-AUDIT-002).
    if isinstance(value, str) and value.strip().isascii() and value.strip().isdigit():
        return int(value.strip())
    return None


def _to_float(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
