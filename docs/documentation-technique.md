# ASSR Sentinel — Documentation technique

*Livrable du cahier des charges §10 (2 à 3 pages). Version 1.2.1.*

## 1. Architecture

Application Python 3.11+ en ligne de commande, **bibliothèque standard uniquement**, sans réseau.

```text
main.py              point d'entrée : arguments, menu, codes de sortie
src/commandes.py     les 5 traitements (menu ET commandes) : charge, appelle les modules, affiche
src/config.py        lecture et validation de config.json
src/inventory.py     F1  inventaire JSON / CSV
src/supervision.py   F2  supervision simulée
src/logs.py          F3  journaux SSH, statistiques, règles R1 / R2
src/incidents.py     F4/F5 alertes, incidents, sauvegarde JSON
src/rapports.py      F5  exports CSV / JSON / TXT
src/affichage.py     mise en forme : bannière, tableaux, couleurs
src/models.py        structures de données (dataclasses) partagées
src/exceptions.py    erreurs métier
```

**Règles d'organisation** (vérifiées par `tests/test_architecture.py`) :
- les modules métier ne font ni `print` ni `input` : ils **renvoient** des données ; seul `commandes.py` affiche ;
- chaque module n'importe que `models` et `exceptions` (plus `incidents` pour `rapports`) : aucune dépendance circulaire ;
- une **donnée invalide isolée** devient une `Anomaly` (le traitement continue) ; une **erreur bloquante**
  (fichier absent, JSON invalide, incident inconnu) lève une `SentinelError`, affichée par `main.py` avec le code de sortie 1.

**Parcours d'une donnée** : `ssh.log` → `logs.parse_files` (événements datés, triés) → `logs.detect_r1/r2`
(alertes) → `incidents.merge_alerts` + `save_alerts` (`out/alerts.json`) → menu 4 : `create_incident_from_alert`
(`out/incidents.json`) → menu 5 : `rapports.*` (`out/supervision.csv`, `alertes-incidents.json`, `resume.txt`).

## 2. Formats de données

Détail complet : [`formats-donnees.md`](formats-donnees.md). Tous les fichiers sont en UTF-8 (BOM accepté).

| Fichier | Contenu |
|---|---|
| `config.json` | chemins (relatifs au dossier de la config), seuils N / M et gravité de R1 et R2, fuseau, année des journaux syslog, nombre d'anomalies affichées |
| inventaire `.json` | `{"machines": [{"id", "name", "ip", "environment", "services": [{"name", "port", "timeout"}]}]}` |
| inventaire `.csv` | une ligne par service : `machine_id,name,ip,environment,service_name,port,timeout` |
| `scenarios.json` | `{"results": [{"machine_id", "port", "timestamp", "status": "UP/DOWN/ERROR", "detail"}]}` |
| journaux SSH | lignes syslog (`Nov 30 08:00:05 hôte sshd[pid]: …`) ou ISO 8601 (`2026-11-30T09:00:00+00:00 hôte sshd[pid]: …`) |

Messages SSH reconnus : `Accepted …` (succès) ; `Failed … for [invalid user] …` et `User … not allowed` (échecs) ;
`Invalid user …` est compté à part, pas comme un échec (sinon une même tentative compterait deux fois).

## 3. Règles de validation

- **Inventaire** : machine rejetée si un champ manque, si l'IP n'est pas une IPv4 valide ou si l'environnement
  n'est ni `production` ni `test` ; un service au port hors 1-65535 est rejeté seul ; une machine sans service
  valide est rejetée ; pour un identifiant en double, la **première occurrence valide** est gardée.
- **Supervision** : le résultat le plus récent l'emporte ; à date égale, le plus défavorable (ERROR > DOWN > UP) ;
  un service sans résultat est en ERROR ; tout est signalé comme anomalie.
- **Configuration** : types et bornes vérifiés clé par clé (un booléen n'est pas accepté comme nombre).

## 4. Règles de détection

Les seuils viennent de `config.json` (par défaut N = 5, M = 10 min) : on peut les changer **sans modifier le code**.
Les événements sont **triés par date** avant la détection : l'ordre des lignes dans le fichier n'a aucun effet.

- **R1 — N échecs d'une même IP en M minutes.** Pour chaque IP, on part du premier échec et on prend tous les
  échecs à moins de M minutes de lui (**bornes incluses** : 10 minutes pile comptent). S'il y en a au moins N,
  c'est une rafale → une alerte, puis on reprend après la rafale. Sinon, on avance d'un échec.
- **R2 — succès après au moins N échecs, même compte et même IP, dans les M minutes précédant le succès.**
  Une alerte par succès concerné. Deux comptes différents donnent toujours deux alertes distinctes.

Exemples du jeu de démonstration (`data/ssh.log`) : `198.51.100.99` (5 échecs en 10 min pile) déclenche R1 ;
`203.0.113.77` (au plus 4 échecs par fenêtre de 10 min) ne déclenche pas ; `deploy` depuis `198.51.100.23`
déclenche R2 ; `alice` (3 échecs seulement dans les 10 min avant le succès) ne déclenche pas.

## 5. Choix importants

| Choix | Raison |
|---|---|
| Identifiant d'événement = empreinte SHA-256 de la ligne + rang de la ligne identique dans son fichier | relire le même fichier (ou un fichier renommé, ou deux fichiers qui se recouvrent) ne crée pas de doublon, mais deux échecs identiques à la même seconde restent deux échecs |
| Identifiant d'alerte stable (règle, IP, compte, événement de départ) | une seconde analyse ne recrée pas les mêmes alertes ; R1 : une alerte qui partage un événement avec une alerte connue est considérée comme connue |
| Au plus un incident par alerte, numéros `INC-0001`… | relancer le programme ne crée pas de doublon d'incident |
| Transitions OPEN → IN_PROGRESS → RESOLVED uniquement | cahier des charges F4 ; toute autre transition est refusée sans modifier l'incident |
| Écriture JSON atomique (fichier temporaire puis `os.replace`) | une erreur pendant l'écriture ne détruit pas la sauvegarde ; un fichier illisible n'est jamais écrasé |
| Menu **et** commandes (`python main.py analyze`…) | menu exigé par le cahier des charges ; les commandes donnent un code de sortie utilisable dans les tests |
| Couleurs seulement dans un vrai terminal | une sortie redirigée vers un fichier reste lisible (pas de codes ANSI) |

## 6. Limites connues

- Déduplication imparfaite par nature : les journaux SSH n'ont pas d'identifiant unique (deux machines écrivant
  exactement la même ligne seraient confondues).
- Journaux syslog sans année : l'année vient de `logs.default_year` ; un journal à cheval sur le 1er janvier n'est pas géré.
- Fuseaux : `UTC` ou décalage fixe (`+01:00`) uniquement ; les lignes `message repeated N times` ne sont pas décomptées.
- Une seule instance du programme doit écrire à la fois (pas de verrou de fichier).
- Supervision uniquement simulée (le contrôle TCP réel est une extension facultative non réalisée).

## 7. Tests

`python -m unittest discover -s tests -v` — 223 tests, tous réussis avec Flask ; sans Flask, 180 réussis et 43 tests web ignorés (détail : [`plan-de-tests.md`](plan-de-tests.md)),
dont les cas limites du cahier des charges : seuil exact et seuil − 1, fenêtre exacte et dépassée d'une seconde,
lignes désordonnées ou malformées, fichier vide, analyse répétée, redémarrage, transitions interdites.
Fiche de recette : [`sentinel-crash-test.md`](sentinel-crash-test.md) (10 cas exécutés), rejouée sur un jeu de
données inédit ([`../donnees_inedites/`](../donnees_inedites/README.md)) avec d'autres seuils, sans modifier le code.
