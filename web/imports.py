"""Importation de fichiers depuis le navigateur : inventaire, scénario de supervision, journal SSH.

Chaque fichier envoyé est contrôlé AVANT d'être utilisable :
1. type choisi + extension autorisée, taille ≤ 1 Mio, texte UTF-8 (pas de fichier binaire) ;
2. enregistrement sous un nom GÉNÉRÉ (jamais le nom envoyé : aucun chemin arbitraire possible) ;
3. validation par le moteur Sentinel (mêmes fonctions que la ligne de commande) :
   - erreur bloquante (JSON invalide, structure incorrecte...) → fichier REJETÉ et supprimé ;
   - anomalies partielles (machine invalide, ligne non reconnue...) → fichier accepté, anomalies listées.
Un fichier importé n'est jamais exécuté ; il ne devient actif qu'après « Activer », et un fichier
rejeté ne peut pas l'être : les données actives ne sont donc jamais remplacées par un fichier invalide.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

from src import inventory, logs, supervision
from src.config import parse_timezone
from src.exceptions import SentinelError

from .stockage import VERROU, ecrire_json, lire_json

MAX_OCTETS = 1024 * 1024  # 1 Mio par fichier
MAX_FICHIERS = 50          # entrées conservées dans le registre
MAX_ANOMALIES = 100        # anomalies mémorisées par fichier
def libelle_minuscule(type_fichier: str) -> str:
    """« inventaire », « scénario de supervision », « journal SSH » (sigles conservés)."""
    libelle = TYPES[type_fichier]["libelle"]
    return libelle[0].lower() + libelle[1:]


TYPES = {
    "inventory": {"libelle": "Inventaire", "extensions": (".csv", ".json")},
    "scenario": {"libelle": "Scénario de supervision", "extensions": (".json",)},
    "log": {"libelle": "Journal SSH", "extensions": (".log", ".txt")},
}
#: Paramètres de lecture des fichiers importés (comme config.web.json).
DELAI_PAR_DEFAUT, ANNEE_JOURNAUX, FUSEAU = 3.0, 2026, parse_timezone("UTC")


class ImportRefuse(SentinelError):
    """Fichier refusé avant même la validation par le moteur (type, taille, encodage...)."""


def dossier(root: Path) -> Path:
    return Path(root) / "imports"


def registre(root: Path) -> dict:
    return lire_json(dossier(root) / "registre.json", {"version": 1, "fichiers": [], "actifs": {}})


def importer(root: Path, type_fichier: str, nom_envoye: str, contenu: bytes) -> dict:
    """Contrôle, enregistre et valide un fichier. Renvoie l'entrée du registre (validée ou rejetée)."""
    if type_fichier not in TYPES:
        raise ImportRefuse("type de fichier inconnu : choisissez inventaire, scénario ou journal SSH")
    nom = (Path(nom_envoye or "").name or "sans-nom")[:120]  # affichage seulement (échappé par Jinja)
    extension = Path(nom).suffix.lower()
    if extension not in TYPES[type_fichier]["extensions"]:
        attendues = ", ".join(TYPES[type_fichier]["extensions"])
        raise ImportRefuse(f"« {nom} » : extension non autorisée pour un {TYPES[type_fichier]['libelle'].lower()} (attendu : {attendues})")
    if len(contenu) > MAX_OCTETS:
        raise ImportRefuse(f"« {nom} » : fichier trop volumineux ({len(contenu)} octets, maximum {MAX_OCTETS})")
    try:
        texte = contenu.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ImportRefuse(f"« {nom} » : fichier non textuel ou non encodé en UTF-8") from None
    if "\x00" in texte:
        raise ImportRefuse(f"« {nom} » : fichier binaire refusé")

    identifiant = uuid.uuid4().hex[:12]
    nom_stocke = f"{identifiant}{extension}"  # nom généré : aucune traversée de chemin possible
    with VERROU:
        dossier_fichiers = dossier(root) / "fichiers"
        dossier_fichiers.mkdir(parents=True, exist_ok=True)
        chemin = dossier_fichiers / nom_stocke
        chemin.write_bytes(contenu)
        try:
            validation = _valider(type_fichier, chemin, nom)
        except Exception:  # erreur imprévue : ne pas laisser de fichier orphelin, puis la signaler
            chemin.unlink(missing_ok=True)
            raise
        entree = {"id": identifiant, "type": type_fichier, "nom": nom, "taille": len(contenu),
                  "importe_le": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  "fichier": nom_stocke, **validation}
        if entree["statut"] == "rejeté":
            chemin.unlink(missing_ok=True)  # un fichier invalide n'est pas conservé
            entree["fichier"] = None
        donnees = registre(root)
        donnees["fichiers"].append(entree)
        _limiter(root, donnees)
        ecrire_json(donnees, dossier(root) / "registre.json")
    return entree


def activer(root: Path, identifiant: str) -> dict:
    """Rend un fichier VALIDE actif pour son type (remplace l'ancien fichier actif de ce type)."""
    with VERROU:
        donnees = registre(root)
        entree = _trouver(donnees, identifiant)
        if entree["statut"] != "valide" or not entree.get("fichier"):
            raise ImportRefuse(f"« {entree['nom']} » a été rejeté : il ne peut pas être activé")
        donnees["actifs"][entree["type"]] = identifiant
        ecrire_json(donnees, dossier(root) / "registre.json")
    return entree


def fichiers_actifs(root: Path) -> dict[str, dict]:
    """Fichiers actifs par type : {type: entrée + 'chemin'} (seulement ceux encore présents)."""
    donnees = registre(root)
    actifs = {}
    for type_fichier, identifiant in donnees.get("actifs", {}).items():
        entree = next((e for e in donnees["fichiers"] if e["id"] == identifiant), None)
        if entree and entree.get("fichier") and (dossier(root) / "fichiers" / entree["fichier"]).is_file():
            actifs[type_fichier] = {**entree, "chemin": dossier(root) / "fichiers" / entree["fichier"]}
    return actifs


def complet(root: Path) -> bool:
    return all(t in fichiers_actifs(root) for t in TYPES)


def entree(root: Path, identifiant: str) -> dict:
    return _trouver(registre(root), identifiant)


def apercu(root: Path, ligne: dict) -> dict:
    """Prévisualisation d'un fichier valide, recalculée par le moteur (rien n'est mis en cache)."""
    if ligne["statut"] != "valide" or not ligne.get("fichier"):
        return {}
    chemin = dossier(root) / "fichiers" / ligne["fichier"]
    if ligne["type"] == "inventory":
        return {"machines": inventory.load_inventory(chemin, DELAI_PAR_DEFAUT).machines}
    if ligne["type"] == "scenario":
        resultats, _ = supervision.load_scenarios(chemin, FUSEAU)
        return {"resultats": resultats[:200], "total": len(resultats)}
    analyse = logs.parse_files([chemin], ANNEE_JOURNAUX, FUSEAU)
    return {"evenements": analyse.events[:200], "total": len(analyse.events)}


# --------------------------------------------------------------------------


def _valider(type_fichier: str, chemin: Path, nom: str) -> dict:
    """Validation par le moteur. Renvoie statut, nombre d'éléments valides, résumé et anomalies."""
    try:
        if type_fichier == "inventory":
            resultat = inventory.load_inventory(chemin, DELAI_PAR_DEFAUT)
            valides, anomalies = len(resultat.machines), resultat.anomalies
            resume = f"{valides} machine(s) valide(s), {sum(len(m.services) for m in resultat.machines)} service(s)"
        elif type_fichier == "scenario":
            resultats, anomalies = supervision.load_scenarios(chemin, FUSEAU)
            valides = len(resultats)
            resume = f"{valides} résultat(s) de supervision valide(s)"
        else:
            analyse = logs.parse_files([chemin], ANNEE_JOURNAUX, FUSEAU)
            valides, anomalies = len(analyse.events), analyse.unrecognized
            resume = f"{analyse.total_lines} ligne(s), {valides} événement(s) SSH reconnu(s)"
    except SentinelError as exc:  # erreur bloquante : le fichier est inexploitable
        return {"statut": "rejeté", "valides": 0, "resume": "", "erreur": _masquer(str(exc), chemin, nom),
                "anomalies": [], "nb_anomalies": 0}
    return {"statut": "valide", "valides": valides, "resume": resume, "erreur": None, "nb_anomalies": len(anomalies),
            "anomalies": [{"code": a.code, "location": _masquer(a.location, chemin, nom), "reason": _masquer(a.reason, chemin, nom)} for a in anomalies[:MAX_ANOMALIES]]}


def _masquer(texte: str, chemin: Path, nom: str) -> str:
    """Remplace le chemin interne du fichier stocké par le nom envoyé (aucun chemin serveur affiché)."""
    return str(texte).replace(str(chemin), nom).replace(chemin.name, nom)


def _trouver(donnees: dict, identifiant: str) -> dict:
    for ligne in donnees.get("fichiers", []):
        if ligne["id"] == identifiant:
            return ligne
    raise ImportRefuse(f"fichier importé inconnu : {identifiant}")


def _limiter(root: Path, donnees: dict) -> None:
    """Garde les MAX_FICHIERS entrées les plus récentes, sans jamais retirer un fichier actif."""
    actifs = set(donnees.get("actifs", {}).values())
    while len(donnees["fichiers"]) > MAX_FICHIERS:
        ancien = next((e for e in donnees["fichiers"] if e["id"] not in actifs), None)
        if ancien is None:
            break
        if ancien.get("fichier"):
            (dossier(root) / "fichiers" / ancien["fichier"]).unlink(missing_ok=True)
        donnees["fichiers"].remove(ancien)
