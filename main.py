"""Point d'entrée d'ASSR Sentinel (interface en ligne de commande).

Deux modes d'utilisation, qui appellent exactement les mêmes traitements :

1. Menu interactif (obligatoire, cahier des charges §5) :
       python main.py
       python main.py --config autre.json

2. Commandes (non interactif, utile pour les scripts et les codes de sortie) :
       python main.py inventory [--environment production|test]
       python main.py supervision
       python main.py analyze
       python main.py incidents
       python main.py report
   L'option --config se place AVANT la commande :
       python main.py --config config.json inventory

Codes de sortie :
    0   exécution réussie
    1   erreur métier bloquante ou erreur de fichier (configuration, données...)
    2   arguments de ligne de commande invalides (géré par argparse)
    3   fonctionnalité pas encore implémentée (aucun traitement effectué)
    130 interruption clavier (Ctrl+C)

ÉTAT (P0-FINAL) : le routage du menu et des commandes est en place, mais
aucune fonctionnalité métier n'est implémentée. Chaque option le signale
explicitement ; aucun résultat n'est simulé.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

from src import APP_NAME, __version__
from src.affichage import banner, color_supported
from src.config import AppConfig, load_config
from src.exceptions import ConfigError, SentinelError
from src.models import Environment

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2
EXIT_NOT_IMPLEMENTED = 3
EXIT_INTERRUPTED = 130

#: Configuration par défaut : à côté de main.py, quel que soit le répertoire courant.
DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent / "config.json"


# --------------------------------------------------------------------------
# Catalogue des fonctionnalités (partagé par le menu et les commandes)
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Feature:
    menu_key: str  # choix dans le menu
    command: str  # nom de la commande non interactive
    label: str  # libellé affiché
    module: str  # module qui la réalise
    phase: str  # phase prévue


FEATURES: tuple[Feature, ...] = (
    Feature("1", "inventory", "Charger et valider l'inventaire", "src/inventory.py", "Phase 1"),
    Feature("2", "supervision", "Exécuter la supervision simulée", "src/supervision.py", "Phase 2"),
    Feature("3", "analyze", "Analyser les journaux SSH", "src/logs.py", "Phases 2-3"),
    Feature("4", "incidents", "Consulter et gérer les incidents", "src/incidents.py", "Phase 3"),
    Feature("5", "report", "Exporter les rapports", "src/rapports.py", "Phase 3"),
)


@dataclass(frozen=True)
class RunOptions:
    """Options transmises à un traitement (communes au menu et aux commandes)."""

    environment: Environment | None = None
    color: bool = False


#: Traitement de chaque commande : fonction(config, options, sortie) -> code de sortie.
#: Chaque lot enregistre son traitement DANS SA ZONE (voir plus bas et docs/missions/).
Handler = Callable[[AppConfig, RunOptions, TextIO], int]
HANDLERS: dict[str, Handler] = {}


# ==========================================================================
# Traitements des commandes — UNE ZONE PAR LOT
# Règle d'intégration parallèle : chaque lot ne modifie QUE sa propre zone.
# Toute autre modification de main.py passe par le responsable de l'intégration.
# Un traitement affiche via ``out`` (print(..., file=out)), met en forme avec
# src/affichage.py et renvoie un code de sortie (EXIT_OK, EXIT_ERROR...).
# ==========================================================================

# --- ZONE LOT A — inventory (Membre A, feature/inventory-cli) -------------
# À implémenter : def run_inventory(config, options, out) -> int
#                 HANDLERS["inventory"] = run_inventory
# --- FIN ZONE LOT A --------------------------------------------------------


# --- ZONE LOT B — supervision (Membre B, feature/supervision) -------------
# À implémenter : def run_supervision(config, options, out) -> int
#                 HANDLERS["supervision"] = run_supervision
# --- FIN ZONE LOT B --------------------------------------------------------


# --- ZONE LOT C — analyze (Membre C, feature/ssh-detection) ---------------
# À implémenter : def run_analyze(config, options, out) -> int
#                 HANDLERS["analyze"] = run_analyze
# --- FIN ZONE LOT C --------------------------------------------------------


# --- ZONE LOT D — incidents, report (Membre D, feature/incidents-reports) --
# À implémenter : def run_incidents(config, options, out) -> int
#                 def run_report(config, options, out) -> int
#                 HANDLERS["incidents"] = run_incidents
#                 HANDLERS["report"] = run_report
# --- FIN ZONE LOT D --------------------------------------------------------


def run_feature(feature: Feature, config: AppConfig, options: RunOptions, out: TextIO) -> int:
    """Exécute une fonctionnalité, ou signale honnêtement qu'elle n'existe pas encore."""
    handler = HANDLERS.get(feature.command)
    if handler is None:
        print(f"[NON IMPLÉMENTÉ] {feature.label}", file=out)
        print(f"  Module : {feature.module} — prévu en {feature.phase}.", file=out)
        print("  Aucun traitement n'a été effectué.", file=out)
        return EXIT_NOT_IMPLEMENTED
    return handler(config, options, out)


# --------------------------------------------------------------------------
# Arguments
# --------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="main.py",
        description=f"{APP_NAME} — supervision simulée, analyse de journaux SSH et gestion des incidents.",
        epilog="Sans commande, le menu interactif est affiché.",
    )
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {__version__}")
    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG_PATH),
        metavar="CHEMIN",
        help="fichier de configuration JSON (défaut : config.json à côté de main.py)",
    )
    parser.add_argument("--no-color", action="store_true", help="désactive les couleurs")
    commands = parser.add_subparsers(dest="command", metavar="COMMANDE", title="commandes")
    for feature in FEATURES:
        sub = commands.add_parser(feature.command, help=f"{feature.label} (menu {feature.menu_key})")
        if feature.command == "inventory":
            sub.add_argument(
                "--environment",
                choices=[env.value for env in Environment],
                help="n'afficher que les machines de cet environnement",
            )
    return parser


# --------------------------------------------------------------------------
# Menu interactif
# --------------------------------------------------------------------------


def render_menu(color: bool = False) -> str:
    lines = [banner(APP_NAME, __version__, color=color), ""]
    lines += [f"{feature.menu_key}. {feature.label}" for feature in FEATURES]
    lines.append("0. Quitter")
    return "\n".join(lines)


def run_menu(config: AppConfig, input_func: Callable[[str], str] = input, color: bool = False) -> int:
    """Boucle du menu. Renvoie le code de sortie."""
    by_key = {feature.menu_key: feature for feature in FEATURES}
    while True:
        print()
        print(render_menu(color))
        print()
        try:
            choice = input_func("Votre choix : ").strip()
        except EOFError:  # entrée standard fermée (ex. fin d'un fichier redirigé)
            print("\nFin de l'entrée standard. Au revoir.")
            return EXIT_OK

        if choice == "0":
            print("Au revoir.")
            return EXIT_OK
        feature = by_key.get(choice)
        if feature is None:
            print(f"Choix invalide : \"{choice}\". Saisissez un nombre entre 0 et {len(FEATURES)}.")
            continue
        print()
        try:
            run_feature(feature, config, RunOptions(color=color), sys.stdout)
        except SentinelError as exc:  # erreur métier prévue : message clair, on continue
            print(f"Erreur : {exc}")
        except Exception as exc:  # filet de sécurité : pas de plantage non maîtrisé
            print(f"Erreur inattendue ({type(exc).__name__}) : {exc}")
            print("Merci de signaler ce problème avec les données utilisées.")


# --------------------------------------------------------------------------
# Point d'entrée
# --------------------------------------------------------------------------


def configure_output_encoding(streams: Iterable[object] | None = None) -> None:
    """Force l'UTF-8 sur les sorties (correction de l'anomalie ANO-P0-001).

    Sous Windows, une sortie redirigée (tube, fichier) utilise sinon l'encodage
    local (cp1252) : les accents deviennent illisibles pour un programme qui
    attend de l'UTF-8. Un caractère impossible à encoder est remplacé au lieu
    de provoquer une erreur. Les flux sans ``reconfigure`` (ex. ``io.StringIO``
    dans les tests) sont laissés tels quels.
    """
    for stream in (sys.stdout, sys.stderr) if streams is None else streams:
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (OSError, ValueError):  # flux qui refuse le changement : on garde son encodage
            pass


def main(argv: list[str] | None = None, input_func: Callable[[str], str] = input) -> int:
    args = build_parser().parse_args(argv)
    color = not args.no_color and color_supported(sys.stdout)
    try:
        try:
            config = load_config(args.config)
        except ConfigError as exc:
            print(f"Erreur de configuration : {exc}", file=sys.stderr)
            return EXIT_ERROR

        if args.command is None:
            return run_menu(config, input_func, color)
        feature = next(f for f in FEATURES if f.command == args.command)
        options = RunOptions(environment=_environment(args), color=color)
        out = sys.stdout if feature.command in HANDLERS else sys.stderr
        return run_feature(feature, config, options, out)
    except SentinelError as exc:  # erreur métier prévue (mode commande)
        print(f"Erreur : {exc}", file=sys.stderr)
        return EXIT_ERROR
    except KeyboardInterrupt:
        print("\nInterruption clavier. Au revoir.")
        return EXIT_INTERRUPTED
    except Exception as exc:  # filet de sécurité du mode commande (ANO-P0-005)
        print(f"Erreur inattendue ({type(exc).__name__}) : {exc}", file=sys.stderr)
        print("Merci de signaler ce problème avec les données utilisées.", file=sys.stderr)
        return EXIT_ERROR


def _environment(args: argparse.Namespace) -> Environment | None:
    value = getattr(args, "environment", None)
    return Environment(value) if value else None


if __name__ == "__main__":
    configure_output_encoding()
    sys.exit(main())
