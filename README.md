# ASSR Sentinel

Plateforme Python **locale, en ligne de commande**, de supervision simulée de services,
d'analyse de journaux SSH et de gestion des incidents de sécurité.

Projet de synthèse — Licence professionnelle ASSR — équipe de quatre étudiants.
Remise et soutenance : **7 décembre 2026**. Version actuelle : **1.0.0.dev0** (développement).

> ⚠️ **État actuel : fondations qualifiées (P0-GATE).** Le menu, les commandes et la configuration fonctionnent,
> mais **aucune fonctionnalité métier (F1 à F5) n'est encore implémentée**. Chaque option l'indique
> explicitement (« NON IMPLÉMENTÉ », code de sortie 3) et n'affiche aucun faux résultat.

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
- Facultatif : VS Code avec les extensions *Python* et *Python Debugger* (configurations fournies dans `.vscode/`).

## Installation

```bash
git clone https://github.com/KxlSys/Sentinel.git assr-sentinel
cd assr-sentinel
python main.py --version
```

Aucune installation de paquet n'est nécessaire.

## Commandes

| Commande | Effet |
|---|---|
| `python main.py` | menu interactif avec `config.json` (situé à côté de `main.py`) |
| `python main.py --config chemin/config.json` | menu avec une autre configuration |
| `python main.py inventory [--environment production\|test]` | inventaire (non interactif) |
| `python main.py supervision` | supervision simulée |
| `python main.py analyze` | analyse des journaux SSH |
| `python main.py incidents` | incidents |
| `python main.py report` | export des rapports |
| `python main.py --no-color` | désactive les couleurs |
| `python main.py --version` / `--help` | version / aide |

`--config` se place **avant** la commande : `python main.py --config config.json inventory`.

| Code de sortie | Signification |
|---|---|
| 0 | succès |
| 1 | erreur bloquante (configuration, fichier…) |
| 2 | arguments invalides |
| 3 | fonctionnalité non implémentée (aucun traitement) |
| 130 | interruption (Ctrl+C) |

Menu interactif :

```text
1. Charger et valider l'inventaire
2. Exécuter la supervision simulée
3. Analyser les journaux SSH
4. Consulter et gérer les incidents
5. Exporter les rapports
0. Quitter
```

Les couleurs (accents cyan, statuts UP / DOWN / ERROR) ne sont utilisées que dans un terminal compatible ;
jamais si la sortie est redirigée ou si la variable `NO_COLOR` est définie. La sortie est toujours en UTF-8.

## Configuration

Fichier `config.json` (détail de chaque clé : [`docs/formats-donnees.md`](docs/formats-donnees.md)).
Les seuils R1/R2 (N, M), les gravités et tous les chemins s'y trouvent ; **aucun seuil n'est codé en dur**.
Les chemins relatifs sont résolus depuis le dossier du fichier de configuration.

## Architecture

```text
main.py            point d'entrée : menu et commandes
config.json        configuration
src/
  config.py        chargement et validation de la configuration
  models.py        structures de données communes
  exceptions.py    exceptions métier
  affichage.py     mise en forme console (bannière, tableaux, couleurs)
  inventory.py     F1 inventaire
  supervision.py   F2 supervision simulée
  logs.py          F3 journaux SSH, R1/R2
  incidents.py     F4/F5 alertes, incidents, persistance
  rapports.py      F5 exports
data/              jeux de données fictifs
tests/             tests automatisés (unittest)
docs/              documentation (exemples/ : rapports générés, à venir)
out/               fichiers générés (non versionnés)
```

Détails : [`docs/architecture.md`](docs/architecture.md) · contrats : [`docs/contracts.md`](docs/contracts.md) ·
décisions : [`docs/decisions.md`](docs/decisions.md).

## État réel des fonctionnalités

| Fonctionnalité | État |
|---|---|
| Menu interactif et commandes, codes de sortie, erreurs de saisie, Ctrl+C | ✅ fait (routage) |
| Chargement et validation de `config.json` | ✅ fait et testé |
| Affichage (bannière, tableaux, couleurs facultatives, UTF-8, récapitulatif des anomalies limité) | ✅ fait et testé |
| F1 Inventaire | ⏳ contrat et règles définis, non implémenté (Phase 1) |
| F2 Supervision simulée | ⏳ contrat défini, non implémenté (Phase 2) |
| F3 Analyse SSH, R1/R2 | ⏳ contrat et stratégie définis, non implémenté (Phases 2-3) |
| F4 Alertes et incidents | ⏳ contrat défini, non implémenté (Phase 3) |
| F5 Persistance et rapports | ⏳ contrat défini, non implémenté (Phase 3) |

Suivi complet : [`docs/exigences.md`](docs/exigences.md).

## Tests

```bash
python -m unittest discover -s tests -v
```

À lancer **depuis la racine du dépôt**. État au 30/11/2026 : **86 tests, tous réussis** — configuration,
interface, présentation, structure, contrats, intégration et non-régression.
**Aucun ne valide encore les fonctionnalités métier F1 à F5.**
Plan complet : [`docs/plan-de-tests.md`](docs/plan-de-tests.md) · Crash Test : [`docs/sentinel-crash-test.md`](docs/sentinel-crash-test.md).

## Scénarios de démonstration

Les données de `data/` contiennent volontairement des cas limites (identifiant dupliqué, IP invalide,
port 70000, champ manquant, machine sans service, lignes SSH désordonnées ou malformées, R1/R2 positifs
et contre-exemples, fenêtre exacte, seuil − 1). Liste et résultats attendus : [`docs/formats-donnees.md`](docs/formats-donnees.md).

## Limitations connues

- Fonctionnalités métier non implémentées (voir tableau ci-dessus).
- Fuseaux horaires : `"UTC"` ou décalage fixe `"+HH:MM"` uniquement (les noms comme `Europe/Paris` nécessiteraient le paquet externe `tzdata` sous Windows).
- Journaux syslog sans année : l'année vient de `logs.default_year` ; un journal à cheval sur deux années n'est pas géré.
- Déduplication des événements : non parfaite par nature (pas d'identifiant dans les journaux SSH) ; limites dans `docs/contracts.md` §8.4.
- Persistance : une seule instance du programme doit écrire à la fois.
- Supervision TCP réelle : non prévue dans le socle (extension facultative, cibles autorisées uniquement).
- Testé localement sous Windows 11 / Python 3.13 ; Linux et Python 3.11 / 3.12 sont vérifiés par la CI.

## Documentation

| Document | Contenu |
|---|---|
| [`docs/architecture.md`](docs/architecture.md) | modules, dépendances, choix |
| [`docs/contracts.md`](docs/contracts.md) | fonctions publiques, stratégies techniques |
| [`docs/decisions.md`](docs/decisions.md) | registre des décisions (CDC / S3 / INT) |
| [`docs/formats-donnees.md`](docs/formats-donnees.md) | formats d'entrée et jeux de démonstration |
| [`docs/exigences.md`](docs/exigences.md) | matrice de traçabilité |
| [`docs/plan-de-tests.md`](docs/plan-de-tests.md) | tests existants et plan de recette |
| [`docs/sentinel-crash-test.md`](docs/sentinel-crash-test.md) | fiche de recette S3 |
| [`docs/journal-anomalies.md`](docs/journal-anomalies.md) | anomalies, corrections, non-régression |
| [`docs/guide-debug-python.md`](docs/guide-debug-python.md) | débogage avec VS Code |
| [`docs/guide-demo-assr.md`](docs/guide-demo-assr.md) | exercices autonomes (hors dépôt) |
| [`docs/preparation-soutenance.md`](docs/preparation-soutenance.md) | questions, démonstrations, bilan |
| [`docs/missions/`](docs/missions/README.md) | fiches de mission des lots A à D, règles d'intégration |
| [`docs/planning.md`](docs/planning.md) · [`docs/journal-equipe.md`](docs/journal-equipe.md) | organisation |
| [`docs/transparence-ia.md`](docs/transparence-ia.md) | utilisation déclarée de l'IA |

## Contribuer

Voir [`CONTRIBUTING.md`](CONTRIBUTING.md).
