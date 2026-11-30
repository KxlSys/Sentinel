# ASSR Sentinel

Application Python en ligne de commande qui :
- charge et valide un **inventaire** de machines (JSON ou CSV) ;
- exécute une **supervision simulée** des services (statuts UP / DOWN / ERROR lus dans un fichier, sans réseau) ;
- **analyse des journaux SSH** et détecte deux règles : **R1** (N échecs d'une IP en M minutes) et
  **R2** (connexion réussie après N échecs, même compte et même IP) ;
- gère des **alertes** et des **incidents** (OPEN → IN_PROGRESS → RESOLVED) sauvegardés en JSON ;
- exporte des **rapports** CSV, JSON et TXT.

Projet de Licence professionnelle ASSR — remise et soutenance le 7 décembre 2026. Version 1.0.0.dev0.

## Prérequis

- **Python 3.11 ou plus** (Windows, Linux, macOS) : `python --version` (ou `python3`).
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
========================================
             ASSR SENTINEL
              v1.0.0.dev0
========================================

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

| Accueil | Supervision |
|---|---|
| ![Accueil](docs/captures/01-accueil.svg) | ![Supervision](docs/captures/03-supervision.svg) |

Toutes les captures : [`docs/captures/`](docs/captures/) — inventaire, supervision, analyse SSH, incidents,
rapports. Ce sont des rendus SVG de la sortie réelle (couleurs comprises) obtenue avec les données de
démonstration ; aucun chiffre n'a été retouché.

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

À lancer depuis la racine du dépôt : 175 tests (173 réussis, 2 ignorés car devenus sans objet).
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

## Soutenance

Contenu des 6 diapositives, scénario de démonstration à 4 et test présenté par chaque membre :
[`docs/soutenance.md`](docs/soutenance.md).

## Équipe et IA

Journal d'équipe : [`docs/journal-equipe.md`](docs/journal-equipe.md) · utilisation de l'IA :
[`docs/transparence-ia.md`](docs/transparence-ia.md) · règles Git : [`CONTRIBUTING.md`](CONTRIBUTING.md).
