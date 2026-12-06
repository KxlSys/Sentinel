# ASSR Sentinel

[![CI](https://github.com/KxlSys/Sentinel/actions/workflows/ci.yml/badge.svg)](https://github.com/KxlSys/Sentinel/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-39c5cf)
![Version](https://img.shields.io/badge/version-1.2.1-39c5cf)
![Dépendances](https://img.shields.io/badge/d%C3%A9pendances-aucune-3fb950)

**Outil de cybersécurité en ligne de commande** : supervision simulée d'un parc de serveurs, détection
d'attaques SSH et suivi des incidents — en Python, bibliothèque standard uniquement, hors ligne.

Projet de synthèse de Licence professionnelle ASSR — remise et soutenance le 7 décembre 2026.

![Accueil d'ASSR Sentinel](docs/captures/01-accueil.svg)

## Fonctionnalités

| | Fonctionnalité | En bref |
|---|---|---|
| F1 | **Inventaire** | machines et services depuis un JSON ou un CSV ; doublons, IP invalides, ports hors limites et champs manquants rejetés et listés |
| F2 | **Supervision simulée** | statuts UP / DOWN / ERROR lus dans un scénario (aucun réseau) ; bilan par machine et global |
| F3 | **Analyse SSH** | journaux syslog et ISO 8601 ; échecs par IP et par compte ; top 3 des IP ; lignes non reconnues comptées |
| F3 | **Détection** | **R1** : N échecs d'une IP en M minutes · **R2** : connexion réussie après N échecs (même compte, même IP) |
| F4 | **Incidents** | une alerte → un incident ; OPEN → IN_PROGRESS → RESOLVED ; historique daté |
| F5 | **Sauvegarde et rapports** | JSON atomique conservé entre deux lancements ; rapports CSV, JSON et TXT |
| F6 | **Interface** | menu interactif et commandes ; messages d'erreur clairs ; codes de sortie |

**Identité visuelle** : terminal sombre, accents cyan, tableaux alignés, statuts UP en vert, DOWN en rouge,
ERROR en orange, gravités du vert (LOW) au rouge vif (CRITICAL). Les couleurs ne s'affichent que dans un
terminal compatible : en sortie redirigée, avec `--no-color` ou la variable `NO_COLOR`, le texte reste propre.

## Prérequis

- **Python 3.11 ou plus** (Windows et Linux, vérifiés par la CI ; macOS non vérifié) : `python --version` (ou `python3`).
- Aucune bibliothèque externe, aucun accès Internet.

## Installation

```bash
git clone https://github.com/KxlSys/Sentinel.git assr-sentinel
cd assr-sentinel
python main.py --version
```

## Utilisation

### Menu

```bash
python main.py
```

```text
==============================================================
     ####  #####  #   #  #####  ###  #   #  #####  #
    #      #      ##  #    #     #   ##  #  #      #
     ###   ####   # # #    #     #   # # #  ####   #
        #  #      #  ##    #     #   #  ##  #      #
    ####   #####  #   #    #    ###  #   #  #####  #####

    ASSR SENTINEL | supervision · journaux SSH · incidents
    v1.0.0 | MODE SIMULATION (aucun accès réseau, données fictives)
==============================================================

1. Charger et valider l'inventaire
2. Exécuter la supervision simulée
3. Analyser les journaux SSH
4. Consulter et gérer les incidents
5. Exporter les rapports
0. Quitter
```

Le menu 4 propose : lister les incidents et les alertes sans incident, convertir une alerte en incident
(par son numéro ou son identifiant), ouvrir un incident (détail et historique), changer son statut.

### Commandes (même fonctionnement, sans menu)

| Commande | Effet |
|---|---|
| `python main.py inventory [--environment production\|test]` | inventaire, filtre, anomalies |
| `python main.py supervision` | supervision simulée, bilans par machine et global |
| `python main.py analyze` | analyse des journaux, top 3 des IP, alertes R1 / R2 (enregistrées sans doublon) |
| `python main.py incidents` | liste des incidents et des alertes sans incident |
| `python main.py incidents --convert 1` | convertit l'alerte n°1 (ou `--convert R1-…`) en incident |
| `python main.py incidents --show 1` | détail et historique de `INC-0001` |
| `python main.py incidents --status 1 IN_PROGRESS --comment "texte"` | change le statut |
| `python main.py report` | écrit `out/supervision.csv`, `out/alertes-incidents.json`, `out/resume.txt` |
| `python main.py --config autre.json analyze` | utilise une autre configuration (`--config` **avant** la commande) |
| `python main.py --no-color …` | sans couleurs |

Codes de sortie : `0` réussite · `1` erreur (fichier absent, JSON invalide, incident inconnu, transition interdite)
· `2` arguments invalides · `130` Ctrl+C.

## Configuration

Tout se règle dans `config.json`, **sans modifier le code** : chemins des fichiers, seuils de R1 et R2
(`failure_threshold` = N, `window_minutes` = M), gravité des alertes, fuseau et année des journaux,
nombre d'anomalies affichées. Les chemins relatifs partent du dossier de `config.json`.
Détail : [`docs/formats-donnees.md`](docs/formats-donnees.md).

## Démonstration rapide

```bash
python main.py inventory        # 3 machines valides, 6 anomalies (doublon, IP invalide, port 70000...)
python main.py supervision      # 7 services : 4 UP, 2 DOWN, 1 ERROR
python main.py analyze          # 4 alertes : R1 sur 3 IP, R2 sur « deploy »
python main.py analyze          # relancé : 0 nouvelle alerte (pas de doublon)
python main.py incidents --convert 1
python main.py report
```

Exemples de rapports générés : [`docs/exemples/`](docs/exemples/).
Pour repartir de zéro : supprimer `out/alerts.json` et `out/incidents.json`.

### Captures (sortie réelle du programme)

**Supervision simulée**

![Supervision](docs/captures/03-supervision.svg)

**Analyse SSH et détection R1 / R2**

![Analyse SSH](docs/captures/04-analyse-ssh.svg)

Toutes les captures : [`docs/captures/`](docs/captures/) (accueil, inventaire, supervision, analyse SSH,
incidents, détail d'un incident, rapports). Ce sont des **rendus SVG de la sortie réelle du terminal**
(couleurs comprises), produits en exécutant la version 1.0.0 sur les données de démonstration — pas des
captures d'écran en pixels ni des maquettes ; aucun chiffre n'a été retouché.

### Données inédites

Un second jeu de données, différent de celui du développement (autres machines, inventaire CSV, seuil R2 = 3,
fuseau +01:00, fichier vide), montre que le programme fonctionne **sans modification du code** :

```bash
python main.py --config donnees_inedites/config.json
```

Résultats attendus et obtenus : [`donnees_inedites/README.md`](donnees_inedites/README.md).

## Tests

```bash
python -m unittest discover -s tests -v
```

À lancer depuis la racine du dépôt : **223 tests, tous réussis** (180 pour la CLI et le moteur, dont 86 tests métier, et 43 pour l'interface web) ; sans Flask, les 180 tests de la CLI passent et les 43 tests web sont ignorés (`python -m unittest` seul fonctionne aussi). CI sur Ubuntu et Windows, Python 3.11 à 3.13.
Plan de tests : [`docs/plan-de-tests.md`](docs/plan-de-tests.md) · Sentinel Crash Test (10/10 OK) :
[`docs/sentinel-crash-test.md`](docs/sentinel-crash-test.md).

## Organisation du code

```text
main.py              menu, commandes, codes de sortie
src/commandes.py     les 5 traitements (chargement + affichage)
src/inventory.py     F1 inventaire          src/incidents.py   F4/F5 alertes, incidents, sauvegarde
src/supervision.py   F2 supervision         src/rapports.py    F5 rapports
src/logs.py          F3 journaux, R1, R2    src/config.py      configuration
src/models.py        structures de données  src/affichage.py   tableaux, couleurs
data/                données fictives       tests/             tests unittest
docs/                documentation          out/               fichiers générés (non versionnés)
```

Documentation technique (architecture, formats, règles de détection, choix) :
[`docs/documentation-technique.md`](docs/documentation-technique.md).

## Limites connues

- Supervision uniquement simulée (contrôle TCP réel non réalisé : extension facultative).
- Journaux syslog sans année : année fixée par `logs.default_year`.
- Fuseaux : `UTC` ou décalage fixe (`+01:00`) seulement.
- Déduplication imparfaite par nature (les journaux SSH n'ont pas d'identifiant unique).
- Une seule instance du programme doit écrire à la fois.

## Interface web (extension facultative, v1.1 → v1.2 interactive)

En complément de la ligne de commande — qui reste l'interface obligatoire et sans dépendance — une interface
web reprend les mêmes traitements : tableau de bord, inventaire, supervision, analyse SSH, alertes, incidents,
rapports et réglages R1 / R2. Thème sombre, graphiques SVG, affichage adapté aux smartphones, aucune
ressource externe. Ses données sont séparées de celles de la CLI (`out/web/`).

**v1.2** : import sécurisé de fichiers fictifs (inventaire, scénario, journal SSH) avec
validation et aperçu, sélecteur de jeu de données (démonstration, inédites, importées) aux résultats isolés,
supervision et analyse à la demande horodatées, actions rapides, historique des opérations, filtres et
recherche. Démonstration complète possible **depuis le navigateur seul** : voir le
[guide d'utilisation](docs/guide-utilisateur-web.md).

```bash
python -m venv .venv && .venv/bin/python -m pip install -r requirements.txt   # Windows : .venv\Scripts\python
.venv/bin/python -m waitress --listen=127.0.0.1:8765 wsgi:app                    # puis http://127.0.0.1:8765
```

![Tableau de bord web v1.2](docs/captures/web-v12/14-tableau-de-bord-import.png)

Captures réelles (ordinateur et smartphone) : v1.2 [`docs/captures/web-v12/`](docs/captures/web-v12/), v1.1 [`docs/captures/web/`](docs/captures/web/) · déploiement
(dépendances, paramètres, lancement, arrêt) : [`docs/deploiement-web.md`](docs/deploiement-web.md).

## Soutenance

Le support de six diapositives est conservé dans
[`docs/soutenance/ASSR-Sentinel-Soutenance.pptx`](docs/soutenance/ASSR-Sentinel-Soutenance.pptx).
Les notes de préparation internes sont distribuées séparément à l'équipe.

## Équipe et IA

Journal d'équipe : [`docs/journal-equipe.md`](docs/journal-equipe.md) · utilisation de l'IA :
[`docs/transparence-ia.md`](docs/transparence-ia.md) · règles Git : [`CONTRIBUTING.md`](CONTRIBUTING.md).
