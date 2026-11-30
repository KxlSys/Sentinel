"""Mise en forme des affichages console (couche de présentation).

Responsabilité : transformer des données en TEXTE (bannière, tableaux,
statuts colorés). Ce module ne fait aucun ``print`` et aucun ``input`` :
il renvoie des chaînes, que ``main.py`` affiche. On peut donc le tester
facilement et l'utiliser avec une sortie redirigée vers un fichier.

Couleurs : codes ANSI, FACULTATIFS. Elles ne sont activées que si la sortie
est un vrai terminal qui les comprend, et jamais si la variable d'environnement
``NO_COLOR`` existe (convention https://no-color.org) ou si l'option
``--no-color`` est utilisée. Une sortie redirigée n'est donc jamais colorée.

Dépendances autorisées : models (bibliothèque standard : os).
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping, Sequence
from typing import TextIO

from .models import Anomaly, ServiceStatus, Severity

_ANSI = {
    "cyan": "\033[1;36m",       # cyan vif : identité visuelle (bannière, titres)
    "green": "\033[32m",
    "red": "\033[31m",
    "bold_red": "\033[1;31m",
    "orange": "\033[38;5;208m",  # orange (palette 256 couleurs)
    "yellow": "\033[33m",
    "bold": "\033[1m",
    "dim": "\033[2m",
}
_RESET = "\033[0m"
_ANSI_CODE = re.compile(r"\033\[[0-9;]*m")

#: Couleur associée à chaque statut de service.
STATUS_COLORS: dict[ServiceStatus, str] = {
    ServiceStatus.UP: "green",
    ServiceStatus.DOWN: "red",
    ServiceStatus.ERROR: "orange",
}

#: Couleur associée à chaque gravité d'alerte ou d'incident.
SEVERITY_COLORS: dict[Severity, str] = {
    Severity.LOW: "green",
    Severity.MEDIUM: "yellow",
    Severity.HIGH: "orange",
    Severity.CRITICAL: "bold_red",
}

# Police « bloc » (5 lignes) pour la grande bannière : seulement les lettres utiles.
_BIG_FONT = {
    "S": [" ####", "#    ", " ### ", "    #", "#### "],
    "E": ["#####", "#    ", "#### ", "#    ", "#####"],
    "N": ["#   #", "##  #", "# # #", "#  ##", "#   #"],
    "T": ["#####", "  #  ", "  #  ", "  #  ", "  #  "],
    "I": ["###", " # ", " # ", " # ", "###"],
    "L": ["#    ", "#    ", "#    ", "#    ", "#####"],
}


def color_supported(stream: TextIO, environ: Mapping[str, str] | None = None) -> bool:
    """Indique si l'on peut utiliser des couleurs ANSI sur ``stream``.

    Règles (dans l'ordre) : ``NO_COLOR`` défini → non ; ``TERM=dumb`` → non ;
    sortie qui n'est pas un terminal (fichier, tube) → non ; sous Windows,
    uniquement dans les terminaux connus pour gérer l'ANSI (Windows Terminal,
    terminal VS Code, ANSICON) ; ailleurs → oui.
    """
    env = os.environ if environ is None else environ
    if "NO_COLOR" in env or env.get("TERM") == "dumb":
        return False
    if env.get("FORCE_COLOR"):  # forcer les couleurs (ex. pour réaliser des captures d'écran)
        return True
    isatty = getattr(stream, "isatty", None)
    if isatty is None or not isatty():
        return False
    if os.name == "nt":
        return bool(env.get("WT_SESSION") or env.get("ANSICON") or env.get("TERM_PROGRAM") == "vscode")
    return True


def style(text: str, color: str, enabled: bool) -> str:
    """Entoure ``text`` du code couleur demandé si ``enabled`` est vrai."""
    if not enabled or color not in _ANSI:
        return text
    return f"{_ANSI[color]}{text}{_RESET}"


def big_text(word: str) -> list[str]:
    """Écrit ``word`` en grandes lettres (5 lignes de « # ») avec la police ``_BIG_FONT``."""
    letters = [_BIG_FONT[letter] for letter in word.upper()]
    return ["  ".join(letter[row] for letter in letters).rstrip() for row in range(5)]


def banner(title: str, version: str, width: int = 62, color: bool = False) -> str:
    """Écran d'accueil : « SENTINEL » en grandes lettres, nom complet, version et mode simulation."""
    line = "=" * width
    lines = [style(line, "cyan", color)]
    lines += [style("    " + row, "cyan", color) for row in big_text("sentinel")]
    lines += [
        "",
        "    " + style(title.upper(), "bold", color) + " | supervision · journaux SSH · incidents",
        "    " + style(f"v{version}", "dim", color) + " | " + style("MODE SIMULATION", "green", color)
        + " (aucun accès réseau, données fictives)",
        style(line, "cyan", color),
    ]
    return "\n".join(lines)


def heading(title: str, color: bool = False) -> str:
    """Titre de section « === Titre === » (ASCII : lisible sur toutes les consoles), en cyan si actif."""
    return "\n" + style(f"=== {title} ===", "cyan", color)


def visible_length(text: str) -> int:
    """Longueur affichée d'un texte, sans compter les codes couleur ANSI."""
    return len(_ANSI_CODE.sub("", text))


def format_status(status: ServiceStatus, color: bool = False) -> str:
    """Statut UP / DOWN / ERROR, coloré si demandé (le texte reste toujours lisible sans couleur)."""
    return style(status.value, STATUS_COLORS[status], color)


def format_severity(severity: Severity, color: bool = False) -> str:
    """Gravité LOW / MEDIUM / HIGH / CRITICAL, colorée de vert à rouge vif."""
    return style(severity.value, SEVERITY_COLORS[severity], color)


def success(message: str, color: bool = False) -> str:
    """Message de réussite : « [OK] message » (vert)."""
    return style("[OK]", "green", color) + " " + message


def key_values(pairs: Sequence[tuple[str, object]], color: bool = False) -> str:
    """Petit bloc « libellé : valeur » aligné, pour les compteurs (lignes lues, événements...)."""
    width = max((len(label) for label, _ in pairs), default=0)
    return "\n".join(f"  {label.ljust(width)} : {style(str(value), 'bold', color)}" for label, value in pairs)


def format_table(headers: Sequence[str], rows: Sequence[Sequence[object]], empty_message: str = "(aucune donnée)",
                 color: bool = False) -> str:
    """Tableau texte aligné à gauche, colonnes séparées par deux espaces.

    Exemple :
        machine     port  statut
        ----------  ----  ------
        srv-web-01  80    UP
    """
    cells = [[str(value) for value in row] for row in rows]
    for index, row in enumerate(cells):
        if len(row) != len(headers):
            raise ValueError(f"ligne {index + 1} : {len(row)} colonnes au lieu de {len(headers)}")
    widths = [len(header) for header in headers]
    for row in cells:
        widths = [max(width, visible_length(value)) for width, value in zip(widths, row)]

    def render(values: Sequence[str]) -> str:
        # On complète avec des espaces selon la longueur VISIBLE (les codes couleur ne comptent pas).
        padded = [value + " " * (width - visible_length(value)) for value, width in zip(values, widths)]
        return "  ".join(padded).rstrip()

    lines = [style(render(headers), "bold", color), style(render(["-" * width for width in widths]), "dim", color)]
    if not cells:
        lines.append(empty_message)
    lines += [render(row) for row in cells]
    return "\n".join(lines)


def format_anomalies(anomalies: Sequence[Anomaly], limit: int) -> str:
    """Récapitulatif des anomalies pour la console (décision INT-20).

    La première ligne donne TOUJOURS le total, le nombre affiché et le nombre
    non affiché. Au plus ``limit`` anomalies sont détaillées (``limit`` = 0 :
    aucune). Cette limite ne concerne que l'affichage : la liste complète reste
    disponible pour les exports.
    """
    if limit < 0:
        raise ValueError("limit doit être positif ou nul")
    total = len(anomalies)
    shown = min(total, limit)
    hidden = total - shown
    lines = [f"Anomalies : {total} au total, {shown} affichée(s), {hidden} non affichée(s)"]
    for anomaly in anomalies[:shown]:
        code = f"[{anomaly.code}] " if anomaly.code else ""
        lines.append(f"  - {code}{anomaly.source}, {anomaly.location} : {anomaly.reason}")
    if hidden:
        lines.append(f"  ... {hidden} anomalie(s) supplémentaire(s) : voir les rapports exportés.")
    return "\n".join(lines)
