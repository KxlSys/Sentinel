"""F3 — Analyse des journaux SSH, statistiques et détection R1 / R2.

Étapes :
1. ``parse_line`` reconnaît une ligne (horodatage + message sshd) et crée un ``SshEvent`` ;
2. ``parse_files`` lit les fichiers, compte les lignes non reconnues, supprime les
   doublons d'événements, puis TRIE par date (l'ordre du fichier n'est jamais utilisé) ;
3. ``detect_r1`` / ``detect_r2`` appliquent les règles avec les seuils de config.json.

Formats reconnus : docs/formats-donnees.md §5 (décision INT-21).
"""

from __future__ import annotations

import hashlib
import ipaddress
import re
from collections import Counter
from datetime import datetime, timedelta, tzinfo
from pathlib import Path

from .exceptions import LogFileError
from .models import Alert, Anomaly, FailureStats, LogParseResult, RuleConfig, SshEvent, SshEventType

MONTHS = {name: number for number, name in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}

# Début de ligne : horodatage, hôte, programme[pid]: message
SYSLOG_LINE = re.compile(
    r"^(?P<month>[A-Za-z]{3}) +(?P<day>\d{1,2}) (?P<time>\d{2}:\d{2}:\d{2}) \S+ (?P<program>[\w.-]+)(?:\[\d+\])?: (?P<message>.*)$")
ISO_LINE = re.compile(
    r"^(?P<timestamp>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?) \S+ "
    r"(?P<program>[\w.-]+)(?:\[\d+\])?: (?P<message>.*)$")

# Messages sshd (M1 à M5). "\S+" = un mot sans espace (compte, adresse).
ACCEPTED = re.compile(r"^Accepted \S+ for (?P<user>\S+) from (?P<ip>\S+)(?: port \d+)?(?: .*)?$")          # M1
FAILED = re.compile(r"^Failed \S+ for (?:invalid user )?(?P<user>\S+) from (?P<ip>\S+)(?: port \d+)?(?: .*)?$")  # M2, M3
NOT_ALLOWED = re.compile(r"^User (?P<user>\S+) from (?P<ip>\S+) not allowed because .*$")                   # M4
INVALID_USER = re.compile(r"^Invalid user \S+ from \S+(?: port \d+)?\s*$")                                  # M5


# --------------------------------------------------------------------------
# Lecture des lignes et des fichiers
# --------------------------------------------------------------------------


def parse_line(line: str, source_file: str, line_number: int, occurrence: int,
               default_year: int, default_tz: tzinfo) -> SshEvent | None:
    """Renvoie un ``SshEvent`` si la ligne est une connexion réussie ou échouée, sinon ``None``."""
    raw = line.rstrip("\r\n").rstrip()
    parts = _split(raw, default_year, default_tz)
    if parts is None:
        return None
    timestamp, message = parts
    for pattern, event_type in ((ACCEPTED, SshEventType.SUCCESS), (FAILED, SshEventType.FAILURE),
                                (NOT_ALLOWED, SshEventType.FAILURE)):
        match = pattern.match(message)
        if match and _is_ip(match["ip"]):
            return SshEvent(event_id(raw, occurrence), timestamp, match["ip"], match["user"],
                            event_type, source_file, line_number, raw)
    return None


def parse_files(paths: list[Path], default_year: int, default_tz: tzinfo) -> LogParseResult:
    """Lit un ou plusieurs fichiers de journaux. Erreur : ``LogFileError`` si un fichier manque."""
    result = LogParseResult()
    seen: set[str] = set()
    for path in paths:
        path = Path(path)
        if not path.is_file():
            raise LogFileError(f"fichier de journaux introuvable : {path}")
        try:
            # errors="replace" : un octet illisible donne une ligne non reconnue, pas un plantage.
            lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        except OSError as exc:
            raise LogFileError(f"lecture impossible de {path} : {exc}") from exc
        result.files_read.append(str(path))
        occurrences: Counter[str] = Counter()  # rang de chaque ligne identique DANS ce fichier

        for number, line in enumerate(lines, start=1):
            result.total_lines += 1
            raw = line.rstrip()
            if not raw:
                continue  # ligne vide : ignorée, sans anomalie
            occurrence = occurrences[raw]
            occurrences[raw] += 1
            event = parse_line(raw, str(path), number, occurrence, default_year, default_tz)
            if event is None:
                parts = _split(raw, default_year, default_tz)
                if parts is not None and INVALID_USER.match(parts[1]):
                    result.ignored_lines += 1  # M5 : annonce d'une tentative déjà comptée par M3
                else:
                    result.unrecognized.append(Anomaly(path.name, f"ligne {number}", f"ligne non reconnue : {raw[:80]}",
                                                       "UNRECOGNIZED_LINE"))
            elif event.event_id in seen:
                result.duplicates_ignored += 1  # même événement déjà lu (fichier relu, rotation...)
            else:
                seen.add(event.event_id)
                result.events.append(event)

    result.events.sort(key=lambda e: (e.timestamp, e.source_file, e.line_number))
    return result


def event_id(raw_line: str, occurrence: int) -> str:
    """Empreinte stable : même ligne + même rang -> même identifiant (docs/contracts.md §8.4)."""
    return hashlib.sha256(f"{raw_line.rstrip()}#{occurrence}".encode("utf-8")).hexdigest()[:16]


# --------------------------------------------------------------------------
# Statistiques
# --------------------------------------------------------------------------


def compute_failure_stats(events: list[SshEvent]) -> FailureStats:
    """Nombre d'échecs par IP et par compte."""
    failures = [e for e in events if e.event_type is SshEventType.FAILURE]
    return FailureStats(by_ip=dict(Counter(e.ip for e in failures)), by_user=dict(Counter(e.user for e in failures)))


def top_failing_ips(events: list[SshEvent], limit: int = 3) -> list[tuple[str, int]]:
    """Les ``limit`` IP ayant le plus d'échecs ; à égalité, ordre numérique des adresses."""
    counts = compute_failure_stats(events).by_ip
    ranking = sorted(counts.items(), key=lambda item: (-item[1], _ip_sort_key(item[0])))
    return ranking[:limit]


# --------------------------------------------------------------------------
# Détection
# --------------------------------------------------------------------------


def detect_r1(events: list[SshEvent], rule: RuleConfig) -> list[Alert]:
    """R1 : au moins N échecs pour une même IP dans une fenêtre de M minutes (bornes incluses).

    Pour chaque IP, on part du premier échec et on prend tous les échecs situés à
    moins de M minutes de lui. S'il y en a au moins N : une alerte pour cette
    rafale, puis on continue APRÈS la rafale. Sinon on avance d'un échec.
    """
    if not rule.enabled:
        return []
    window = timedelta(minutes=rule.window_minutes)
    alerts = []
    for ip, failures in _group(events, SshEventType.FAILURE, key=lambda e: e.ip).items():
        start = 0
        while start < len(failures):
            end = start
            while end + 1 < len(failures) and failures[end + 1].timestamp - failures[start].timestamp <= window:
                end += 1
            burst = failures[start:end + 1]
            if len(burst) >= rule.failure_threshold:
                alerts.append(Alert(
                    alert_id=_alert_id("R1", ip, "", burst[0].event_id),
                    rule="R1",
                    timestamp=burst[rule.failure_threshold - 1].timestamp,  # moment où le seuil est atteint
                    ip=ip,
                    severity=rule.severity,
                    description=(f"{len(burst)} échecs SSH depuis {ip} entre {_hm(burst[0])} et {_hm(burst[-1])} "
                                 f"(seuil : {rule.failure_threshold} en {rule.window_minutes} min)"),
                    event_ids=tuple(e.event_id for e in burst),
                ))
                start = end + 1
            else:
                start += 1
    return sorted(alerts, key=lambda a: (a.timestamp, a.ip))


def detect_r2(events: list[SshEvent], rule: RuleConfig) -> list[Alert]:
    """R2 : connexion réussie précédée d'au moins N échecs (même compte, même IP) dans les M minutes."""
    if not rule.enabled:
        return []
    window = timedelta(minutes=rule.window_minutes)
    failures = _group(events, SshEventType.FAILURE, key=lambda e: (e.user, e.ip))
    alerts = []
    for success in (e for e in events if e.event_type is SshEventType.SUCCESS):
        previous = [f for f in failures.get((success.user, success.ip), [])
                    if success.timestamp - window <= f.timestamp <= success.timestamp]
        if len(previous) >= rule.failure_threshold:
            alerts.append(Alert(
                alert_id=_alert_id("R2", success.ip, success.user, success.event_id),
                rule="R2",
                timestamp=success.timestamp,
                ip=success.ip,
                severity=rule.severity,
                description=(f"connexion réussie de « {success.user} » depuis {success.ip} à {_hm(success)} "
                             f"après {len(previous)} échecs en {rule.window_minutes} min "
                             f"(seuil : {rule.failure_threshold})"),
                event_ids=tuple(f.event_id for f in previous) + (success.event_id,),
                user=success.user,
            ))
    return sorted(alerts, key=lambda a: (a.timestamp, a.ip))


# --------------------------------------------------------------------------
# Fonctions internes
# --------------------------------------------------------------------------


def _split(raw: str, default_year: int, default_tz: tzinfo) -> tuple[datetime, str] | None:
    """Renvoie (horodatage, message) pour une ligne sshd, ou None."""
    match = SYSLOG_LINE.match(raw)
    if match:
        month = MONTHS.get(match["month"].lower())
        if month is None:
            return None
        try:
            hour, minute, second = (int(part) for part in match["time"].split(":"))
            timestamp = datetime(default_year, month, int(match["day"]), hour, minute, second, tzinfo=default_tz)
        except ValueError:  # date impossible : 31 novembre, 99:99:99...
            return None
    else:
        match = ISO_LINE.match(raw)
        if not match:
            return None
        try:
            timestamp = datetime.fromisoformat(match["timestamp"])
        except ValueError:
            return None
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=default_tz)
    if match["program"] != "sshd":
        return None
    return timestamp, match["message"]


def _is_ip(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
    except ValueError:
        return False
    return True


def _ip_sort_key(ip: str) -> tuple[int, int]:
    address = ipaddress.ip_address(ip)
    return address.version, int(address)


def _group(events: list[SshEvent], event_type: SshEventType, key) -> dict:
    """Regroupe les événements d'un type ; chaque groupe reste trié par date."""
    groups: dict = {}
    for event in sorted(events, key=lambda e: e.timestamp):
        if event.event_type is event_type:
            groups.setdefault(key(event), []).append(event)
    return groups


def _alert_id(rule: str, ip: str, user: str, anchor_event_id: str) -> str:
    digest = hashlib.sha256(f"{rule}|{ip}|{user}|{anchor_event_id}".encode("utf-8")).hexdigest()
    return f"{rule}-{digest[:16]}"


def _hm(event: SshEvent) -> str:
    return event.timestamp.strftime("%H:%M:%S")
