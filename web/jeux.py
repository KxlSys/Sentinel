"""Jeux de données de l'interface web : démonstration, données inédites, données importées.

- Le jeu ACTIF est mémorisé dans ``out/web/etat.json``.
- Chaque jeu a son propre dossier de résultats ``out/web/jeux/<clé>/`` (alertes, incidents,
  rapports, réglages R1 / R2, exécutions) : les résultats de jeux différents ne se mélangent jamais.
- Le jeu importé est identifié par la combinaison exacte des fichiers activés
  (clé ``import-<empreinte>``) : importer d'autres fichiers crée un nouveau dossier de résultats,
  et revenir aux anciens fichiers retrouve les anciens résultats.
- Les fichiers d'entrée (data/, donnees_inedites/) ne sont jamais modifiés.
"""

from __future__ import annotations

import copy
import hashlib
import json
import shutil
from dataclasses import dataclass
from pathlib import Path

from src.config import AppConfig, parse_config
from src.exceptions import ConfigError

from . import historique, imports
from .stockage import VERROU, ecrire_json, lire_json

DEMO, INEDIT, IMPORT = "demo", "inedit", "import"
LIBELLES = {DEMO: "Données de démonstration", INEDIT: "Données inédites", IMPORT: "Données importées"}
#: Configuration de chaque jeu fourni, relative au dossier de config.web.json.
CONFIGS_FOURNIES = {DEMO: "config.web.json", INEDIT: "donnees_inedites/config.json"}
RULE_KEYS = ("r1", "r2")


@dataclass(frozen=True)
class JeuActif:
    categorie: str     # demo, inedit ou import
    cle: str           # nom du dossier de résultats (ex. "demo", "import-3fa2c1d0")
    libelle: str       # texte affiché dans l'en-tête
    config: AppConfig  # configuration complète du jeu (entrées + dossier de résultats)


def web_root(config_web: Path) -> Path:
    """Dossier des données web (out/web), déduit de config.web.json."""
    data = _lire_config(Path(config_web))
    return parse_config(data, base_dir=Path(config_web).parent).alerts_path.parent


def dossier_resultats(root: Path, cle: str) -> Path:
    return Path(root) / "jeux" / cle


def categorie_active(root: Path) -> str:
    return lire_json(Path(root) / "etat.json", {}).get("jeu", DEMO)


def choisir(config_web: Path, categorie: str) -> JeuActif:
    """Active un jeu (après vérification qu'il est utilisable) et l'inscrit dans l'historique."""
    if categorie not in LIBELLES:
        raise ConfigError(f"jeu de données inconnu : {categorie}")
    root = web_root(config_web)
    with VERROU:
        jeu = charger(config_web, categorie)  # lève une erreur claire si le jeu est incomplet
        ecrire_json({"version": 1, "jeu": categorie}, Path(root) / "etat.json")
    historique.ajouter(root, "Changement de jeu de données", jeu.libelle, f"jeu actif : {jeu.libelle}")
    return jeu


def actif(config_web: Path) -> JeuActif:
    """Jeu actif ; si le jeu importé n'est plus complet, retour aux données de démonstration."""
    root = web_root(config_web)
    _migrer_v11(root)
    categorie = categorie_active(root)
    if categorie == IMPORT and not imports.complet(root):
        categorie = DEMO
    return charger(config_web, categorie)


def charger(config_web: Path, categorie: str, reglages: dict | None = None) -> JeuActif:
    """Construit la configuration d'un jeu : ses fichiers d'entrée + son dossier de résultats.

    ``reglages`` : seuils R1 / R2 à appliquer ; par défaut, ceux enregistrés pour ce jeu.
    """
    config_web = Path(config_web)
    root = web_root(config_web)
    if categorie == IMPORT:
        actifs = imports.fichiers_actifs(root)
        manquants = [imports.TYPES[t]["libelle"].lower() for t in imports.TYPES if t not in actifs]
        if manquants:
            raise ConfigError("jeu importé incomplet : activez d'abord " + ", ".join(manquants)
                              + " depuis « Sources de données »")
        data = copy.deepcopy(_lire_config(config_web))
        base_dir = config_web.parent
        data["inventory"]["path"] = str(actifs["inventory"]["chemin"])
        data["supervision"]["scenario_path"] = str(actifs["scenario"]["chemin"])
        data["logs"]["paths"] = [str(actifs["log"]["chemin"])]
        empreinte = hashlib.sha1("|".join(actifs[t]["id"] for t in imports.TYPES).encode()).hexdigest()[:8]
        cle = f"import-{empreinte}"
        libelle = f"{LIBELLES[IMPORT]} ({actifs['inventory']['nom']}, {actifs['scenario']['nom']}, {actifs['log']['nom']})"
    else:
        chemin = config_web if categorie == DEMO else config_web.parent / CONFIGS_FOURNIES[categorie]
        data = copy.deepcopy(_lire_config(chemin))
        base_dir = chemin.parent
        cle, libelle = categorie, LIBELLES[categorie]

    resultats = dossier_resultats(root, cle)
    data["storage"] = {"incidents_path": str(resultats / "incidents.json"), "alerts_path": str(resultats / "alerts.json")}
    data["reports"] = {"output_directory": str(resultats / "rapports")}
    if reglages is None:
        reglages = lire_json(resultats / "parametres.json", {})
    for key in RULE_KEYS:
        if isinstance(reglages.get(key), dict):
            data["detection"][key].update(reglages[key])
    return JeuActif(categorie, cle, libelle, parse_config(data, base_dir=base_dir, config_path=config_web))


def enregistrer_reglages(jeu: JeuActif, rules: dict[str, dict]) -> JeuActif:
    """Valide les seuils R1 / R2 (même contrôle que config.json, en rechargeant le jeu avec ces
    valeurs) puis les enregistre pour CE jeu seulement. ``ConfigError`` si une valeur est invalide."""
    nouveau = charger(jeu.config.config_path, jeu.categorie, rules)
    ecrire_json({"version": 1, **rules}, jeu.config.alerts_path.parent / "parametres.json")
    return nouveau


def options(config_web: Path) -> list[dict]:
    """Choix proposés dans le sélecteur de l'en-tête (le jeu importé n'est disponible que s'il est complet)."""
    root = web_root(config_web)
    complet = imports.complet(root)
    return [{"categorie": c, "libelle": LIBELLES[c], "disponible": c != IMPORT or complet} for c in LIBELLES]


def empreinte_fichiers(chemins: list[Path]) -> str:
    """Empreinte du contenu des fichiers d'entrée : sert à repérer un résultat devenu obsolète."""
    somme = hashlib.sha256()
    for chemin in chemins:
        somme.update(Path(chemin).read_bytes() if Path(chemin).is_file() else b"<absent>")
    return somme.hexdigest()[:16]


def _lire_config(chemin: Path) -> dict:
    try:
        return json.loads(Path(chemin).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise ConfigError(f"fichier de configuration introuvable : {chemin}") from None
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigError(f"configuration illisible ({chemin}) : {exc}") from exc


def _migrer_v11(root: Path) -> None:
    """v1.1 rangeait les données web directement dans out/web/ : on les COPIE (sans les supprimer)
    dans le dossier du jeu de démonstration, une seule fois."""
    anciens = [Path(root) / n for n in ("alerts.json", "incidents.json", "parametres.json")]
    cible = dossier_resultats(root, DEMO)
    if cible.exists() or not any(f.exists() for f in anciens):
        return
    with VERROU:
        if cible.exists():
            return
        cible.mkdir(parents=True)
        copies = []
        for fichier in anciens:
            if fichier.exists():
                shutil.copy2(fichier, cible / fichier.name)
                copies.append(fichier.name)
    historique.ajouter(root, "Reprise des données v1.1", LIBELLES[DEMO],
                       f"copiés dans jeux/demo : {', '.join(copies)} (originaux conservés)")
