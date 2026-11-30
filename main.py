"""Point d'entrée d'ASSR Sentinel (interface en ligne de commande).

Usage :
    python main.py                       menu interactif avec ./config.json
    python main.py --config autre.json   menu avec une autre configuration
    python main.py --version
    python main.py --help

Codes de sortie :
    0   fin normale
    1   erreur de configuration (fichier introuvable, JSON invalide, valeur incorrecte)
    2   arguments de ligne de commande invalides (argparse)
    130 interruption clavier (Ctrl+C)

PHASE 0 (FOUNDATION) : le menu est en place, mais les options 1 à 5 ne sont
pas encore implémentées et l'indiquent explicitement. Aucun résultat n'est simulé.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from pathlib import Path

from src import APP_NAME, __version__
from src.config import AppConfig, load_config
from src.exceptions import ConfigError, SentinelError

EXIT_OK = 0
EXIT_CONFIG_ERROR = 1
EXIT_INTERRUPTED = 130

#: Configuration par défaut : à côté de main.py, quel que soit le répertoire courant.
DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent / "config.json"

BANNER_WIDTH = 40


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="main.py",
        description=f"{APP_NAME} — supervision simulée, analyse de journaux SSH et gestion des incidents.",
    )
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {__version__}")
    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG_PATH),
        metavar="CHEMIN",
        help="fichier de configuration JSON (défaut : config.json à côté de main.py)",
    )
    return parser


def banner() -> str:
    line = "=" * BANNER_WIDTH
    return "\n".join(
        [line, APP_NAME.upper().center(BANNER_WIDTH).rstrip(), f"v{__version__}".center(BANNER_WIDTH).rstrip(), line]
    )


# --------------------------------------------------------------------------
# Actions du menu
# --------------------------------------------------------------------------


def _not_implemented(feature: str, module: str, phase: str) -> Callable[[AppConfig], None]:
    """Fabrique une action qui signale honnêtement qu'une fonction n'existe pas encore."""

    def action(_config: AppConfig) -> None:
        print(f"\n[NON IMPLÉMENTÉ] {feature}")
        print(f"  Module : {module} — prévu en {phase}.")
        print("  Aucun traitement n'a été effectué.")

    return action


#: (choix, libellé, action). L'ordre est celui affiché.
MENU: list[tuple[str, str, Callable[[AppConfig], None]]] = [
    ("1", "Charger et valider l'inventaire",
     _not_implemented("Chargement et validation de l'inventaire", "src/inventory.py", "Phase 1")),
    ("2", "Exécuter la supervision simulée",
     _not_implemented("Supervision simulée", "src/supervision.py", "Phase 2")),
    ("3", "Analyser les journaux SSH",
     _not_implemented("Analyse des journaux SSH et détection R1/R2", "src/logs.py", "Phases 2-3")),
    ("4", "Consulter et gérer les incidents",
     _not_implemented("Gestion des incidents", "src/incidents.py", "Phase 3")),
    ("5", "Exporter les rapports",
     _not_implemented("Export des rapports", "src/rapports.py", "Phase 3")),
]


def render_menu() -> str:
    lines = [banner(), ""]
    lines += [f"{key}. {label}" for key, label, _ in MENU]
    lines.append("0. Quitter")
    return "\n".join(lines)


def run_menu(config: AppConfig, input_func: Callable[[str], str] = input) -> int:
    """Boucle du menu. Renvoie le code de sortie."""
    actions = {key: action for key, _, action in MENU}
    while True:
        print()
        print(render_menu())
        print()
        try:
            choice = input_func("Votre choix : ").strip()
        except EOFError:  # entrée standard fermée (ex. fin d'un fichier redirigé)
            print("\nFin de l'entrée standard. Au revoir.")
            return EXIT_OK

        if choice == "0":
            print("Au revoir.")
            return EXIT_OK
        action = actions.get(choice)
        if action is None:
            print(f"Choix invalide : \"{choice}\". Saisissez un nombre entre 0 et {len(MENU)}.")
            continue
        try:
            action(config)
        except SentinelError as exc:  # erreur métier prévue : message clair, on continue
            print(f"Erreur : {exc}")
        except Exception as exc:  # filet de sécurité : pas de plantage non maîtrisé
            print(f"Erreur inattendue ({type(exc).__name__}) : {exc}")
            print("Merci de signaler ce problème avec les données utilisées.")


def main(argv: list[str] | None = None, input_func: Callable[[str], str] = input) -> int:
    args = build_parser().parse_args(argv)
    try:
        config = load_config(args.config)
    except ConfigError as exc:
        print(f"Erreur de configuration : {exc}", file=sys.stderr)
        return EXIT_CONFIG_ERROR
    try:
        return run_menu(config, input_func)
    except KeyboardInterrupt:
        print("\nInterruption clavier. Au revoir.")
        return EXIT_INTERRUPTED


if __name__ == "__main__":
    # Sortie en UTF-8 sur toutes les plateformes (sous Windows, une sortie redirigée
    # utiliserait sinon cp1252) ; un caractère non affichable est remplacé, sans plantage.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
