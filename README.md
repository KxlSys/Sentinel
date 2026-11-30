# ASSR Sentinel

Plateforme Python **locale, en ligne de commande**, de supervision simulée de services,
d'analyse de journaux SSH et de gestion des incidents de sécurité.

Projet de synthèse — Licence professionnelle ASSR — équipe de quatre étudiants.
Remise et soutenance : **7 décembre 2026**.

> ⚠️ **État actuel : Phase 0 (FOUNDATION).** Le menu démarre et la configuration est
> chargée et validée, mais **aucune fonctionnalité métier (F1 à F5) n'est encore implémentée**.
> Les options du menu l'indiquent explicitement (« NON IMPLÉMENTÉ ») et n'affichent aucun faux résultat.

## Objectifs

- Charger et valider un inventaire de machines (JSON ou CSV) et signaler les anomalies.
- Superviser des services TCP **en mode simulé** (scénarios JSON, sans réseau).
- Analyser des journaux SSH, compter les échecs et détecter deux règles configurables :
  **R1** (N échecs par IP en M minutes) et **R2** (succès après au moins N échecs, même compte et même IP, en M minutes).
- Créer des alertes, les convertir en incidents, suivre leur cycle OPEN → IN_PROGRESS → RESOLVED.
- Sauvegarder les incidents en JSON et exporter des rapports CSV, JSON et TXT.

## Prérequis

- **Python 3.11 ou supérieur** (Windows, Linux ou macOS). Vérifier : `python --version` (ou `python3 --version`).
- Aucune dépendance externe, aucun accès Internet nécessaire.

## Installation

```bash
git clone <URL-du-dépôt>      # URL à renseigner lorsque le dépôt GitHub sera créé
cd assr-sentinel
python main.py --version
```

Aucune installation de paquet n'est nécessaire.

## Commandes

| Commande | Effet |
|---|---|
| `python main.py` | menu interactif avec `config.json` (situé à côté de `main.py`) |
| `python main.py --config chemin/config.json` | menu avec une autre configuration |
| `python main.py --version` | affiche la version |
| `python main.py --help` | aide |

Codes de sortie : `0` normal · `1` erreur de configuration · `2` arguments invalides · `130` Ctrl+C.

Menu :

```text
1. Charger et valider l'inventaire
2. Exécuter la supervision simulée
3. Analyser les journaux SSH
4. Consulter et gérer les incidents
5. Exporter les rapports
0. Quitter
```

## Configuration

Fichier `config.json` (détail de chaque clé : [`docs/formats-donnees.md`](docs/formats-donnees.md)).
Les seuils R1/R2 (N, M), les gravités et tous les chemins s'y trouvent ; **aucun seuil n'est codé en dur**.
Les chemins relatifs sont résolus depuis le dossier du fichier de configuration.

## Architecture

```text
main.py            point d'entrée, menu
config.json        configuration
src/
  config.py        chargement et validation de la configuration
  models.py        structures de données communes
  exceptions.py    exceptions métier
  inventory.py     F1 inventaire
  supervision.py   F2 supervision simulée
  logs.py          F3 journaux SSH, R1/R2
  incidents.py     F4/F5 alertes, incidents, persistance
  rapports.py      F5 exports
data/              jeux de données fictifs
tests/             tests automatisés (unittest)
docs/              documentation
out/               fichiers générés (non versionnés)
```

Détails : [`docs/architecture.md`](docs/architecture.md) · contrats entre modules : [`docs/contracts.md`](docs/contracts.md).

## État réel des fonctionnalités

| Fonctionnalité | État |
|---|---|
| Menu CLI, gestion des erreurs de saisie, Ctrl+C, fin d'entrée | ✅ fait |
| Chargement et validation de `config.json` | ✅ fait et testé |
| F1 Inventaire | ⏳ contrat défini, non implémenté (Phase 1) |
| F2 Supervision simulée | ⏳ contrat défini, non implémenté (Phase 2) |
| F3 Analyse SSH, R1/R2 | ⏳ contrat défini, non implémenté (Phases 2-3) |
| F4 Alertes et incidents | ⏳ contrat défini, non implémenté (Phase 3) |
| F5 Persistance et rapports | ⏳ contrat défini, non implémenté (Phase 3) |

Suivi complet : [`docs/exigences.md`](docs/exigences.md).

## Tests

```bash
python -m unittest discover -s tests -v
```

À lancer **depuis la racine du dépôt**. État au 30/11/2026 : 42 tests, tous réussis
(configuration, menu, modèles, règles d'architecture, données, contrats d'interface).
Plan complet (T01 à T31) : [`docs/plan-de-tests.md`](docs/plan-de-tests.md).

## Scénarios de démonstration

Les données de `data/` contiennent volontairement des cas limites (identifiant dupliqué,
IP invalide, port 70000, champ manquant, lignes SSH désordonnées ou malformées, R1/R2 positifs
et contre-exemples). Liste détaillée : [`docs/formats-donnees.md`](docs/formats-donnees.md) §6.

## Limitations connues

- Phase 0 : fonctionnalités métier non implémentées (voir tableau ci-dessus).
- Fuseaux horaires : uniquement `"UTC"` ou un décalage fixe `"+HH:MM"` (les noms comme `Europe/Paris`
  nécessiteraient le paquet externe `tzdata` sous Windows).
- Journaux syslog sans année : l'année vient de `logs.default_year` ; un journal à cheval sur deux années n'est pas géré.
- Supervision TCP réelle : non prévue dans le socle (extension facultative, cibles autorisées uniquement).
- Testé localement sous Windows 11 / Python 3.13 uniquement ; Linux et Python 3.11/3.12 seront vérifiés par la CI.

## Contribuer

Voir [`CONTRIBUTING.md`](CONTRIBUTING.md). Utilisation de l'IA : [`docs/transparence-ia.md`](docs/transparence-ia.md).
