"""Point d'entrée d'ASSR Sentinel (interface en ligne de commande).

Deux façons d'utiliser le programme, qui appellent les mêmes traitements
(définis dans src/commandes.py) :

1. Menu interactif (cahier des charges §5) :
       python main.py
       python main.py --config autre.json

2. Commandes (non interactif : scripts, codes de sortie) :
       python main.py inventory [--environment production|test]
       python main.py supervision
       python main.py analyze
       python main.py incidents [--show INC-0001 | --convert ALERTE | --status INC-0001 STATUT [--comment TEXTE]]
       python main.py report
   L'option --config se place AVANT la commande : python main.py --config config.json inventory

Codes de sortie : 0 réussite · 1 erreur (fichier absent, JSON invalide, incident inconnu...)
· 2 arguments invalides · 3 fonctionnalité non implémentée · 130 interruption (Ctrl+C).
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

from src import APP_NAME, __version__, commandes
from src.affichage import banner, color_supported
from src.commandes import EXIT_ERROR, EXIT_OK, RunOptions
from src.config import AppConfig, load_config
from src.exceptions import ConfigError, SentinelError
from src.models import Environment, IncidentStatus

EXIT_USAGE = 2
EXIT_NOT_IMPLEMENTED = 3
EXIT_INTERRUPTED = 130

#: Configuration par défaut : à côté de main.py, quel que soit le répertoire courant.
DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent / "config.json"


@dataclass(frozen=True)
class Feature:
    menu_key: str  # choix dans le menu
    command: str   # nom de la commande
    label: str     # libellé affiché
    module: str    # module métier principal


FEATURES: tuple[Feature, ...] = (
    Feature("1", "inventory", "Charger et valider l'inventaire", "src/inventory.py"),
    Feature("2", "supervision", "Exécuter la supervision simulée", "src/supervision.py"),
    Feature("3", "analyze", "Analyser les journaux SSH", "src/logs.py"),
    Feature("4", "incidents", "Consulter et gérer les incidents", "src/incidents.py"),
    Feature("5", "report", "Exporter les rapports", "src/rapports.py"),
)

#: Traitement de chaque commande : fonction(config, options, sortie) -> code de sortie.
Handler = Callable[[AppConfig, RunOptions, TextIO], int]
HANDLERS: dict[str, Handler] = {
    "inventory": commandes.run_inventory,
    "supervision": commandes.run_supervision,
    "analyze": commandes.run_analyze,
    "incidents": commandes.run_incidents,
    "report": commandes.run_report,
}


def run_feature(feature: Feature, config: AppConfig, options: RunOptions, out: TextIO) -> int:
    """Exécute une fonctionnalité, ou signale honnêtement qu'elle n'existe pas."""
    handler = HANDLERS.get(feature.command)
    if handler is None:
        print(f"[NON IMPLÉMENTÉ] {feature.label}", file=out)
        print(f"  Module : {feature.module}.", file=out)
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
    parser.add_argument("--config", default=str(DEFAULT_CONFIG_PATH), metavar="CHEMIN",
                        help="fichier de configuration JSON (défaut : config.json à côté de main.py)")
    parser.add_argument("--no-color", action="store_true", help="désactive les couleurs")
    commands = parser.add_subparsers(dest="command", metavar="COMMANDE", title="commandes")
    for feature in FEATURES:
        sub = commands.add_parser(feature.command, help=f"{feature.label} (menu {feature.menu_key})")
        if feature.command == "inventory":
            sub.add_argument("--environment", choices=[env.value for env in Environment],
                             help="n'afficher que les machines de cet environnement")
        if feature.command == "incidents":
            action = sub.add_mutually_exclusive_group()
            action.add_argument("--show", metavar="INCIDENT", help="afficher un incident et son historique")
            action.add_argument("--convert", metavar="ALERTE", help="convertir une alerte en incident")
            action.add_argument("--status", nargs=2, metavar=("INCIDENT", "STATUT"),
                                help=f"changer le statut ({', '.join(s.value for s in IncidentStatus)})")
            sub.add_argument("--comment", default="", help="commentaire ajouté à l'historique (avec --status)")
    return parser


def _environment(args: argparse.Namespace) -> Environment | None:
    value = getattr(args, "environment", None)
    return Environment(value) if value else None


def options_from_args(args: argparse.Namespace, color: bool) -> RunOptions:
    status = getattr(args, "status", None)
    return RunOptions(environment=_environment(args), color=color, show=getattr(args, "show", None),
                      convert=getattr(args, "convert", None), status=tuple(status) if status else None,
                      comment=getattr(args, "comment", ""))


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
    options = RunOptions(color=color, interactive=True, input_func=input_func)
    while True:
        print()
        print(render_menu(color))
        print()
        try:
            choice = input_func("Votre choix : ").strip()
            if choice == "0":
                print("Au revoir.")
                return EXIT_OK
            feature = by_key.get(choice)
            if feature is None:
                print(f"Choix invalide : \"{choice}\". Saisissez un nombre entre 0 et {len(FEATURES)}.")
                continue
            run_feature(feature, config, options, sys.stdout)
        except EOFError:  # entrée standard fermée (ex. fin d'un fichier redirigé)
            print("\nFin de l'entrée standard. Au revoir.")
            return EXIT_OK
        except SentinelError as exc:  # erreur prévue : message clair, le menu continue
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
    local (cp1252). Les flux sans ``reconfigure`` (ex. ``io.StringIO``) sont ignorés.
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
        out = sys.stdout if feature.command in HANDLERS else sys.stderr
        return run_feature(feature, config, options_from_args(args, color), out)
    except SentinelError as exc:  # erreur prévue (mode commande)
        print(f"Erreur : {exc}", file=sys.stderr)
        return EXIT_ERROR
    except KeyboardInterrupt:
        print("\nInterruption clavier. Au revoir.")
        return EXIT_INTERRUPTED
    except Exception as exc:  # filet de sécurité du mode commande (ANO-P0-005)
        print(f"Erreur inattendue ({type(exc).__name__}) : {exc}", file=sys.stderr)
        print("Merci de signaler ce problème avec les données utilisées.", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    configure_output_encoding()
    sys.exit(main())
