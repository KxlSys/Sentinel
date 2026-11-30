# Plan de tests

Exigence du cahier des charges : **au moins 10 cas** de recette dont **5 automatisés**.
Objectif interne : **au moins 30 tests pertinents**.

Commande : `python -m unittest discover -s tests -v` (depuis la racine du dépôt).

## 1. Tests réellement exécutés en Phase 0

Exécution du 2026-11-30, Windows 11, Python 3.13.14 : **42 tests, 42 réussis, 0 échec, 0 ignoré**.

| Fichier | Nb | Ce qui est vérifié |
|---|---|---|
| `test_config.py` | 20 | config valide ; fichier absent ; JSON invalide (ligne indiquée) ; chemins relatifs ; seuil modifié pris en compte ; clés manquantes ; types incorrects ; booléen refusé comme entier ; seuils/fenêtres/délai hors limites ; mode et gravité inconnus ; `logs.paths` vide ; année facultative ; fuseaux |
| `test_cli.py` | 8 | menu affiché ; choix invalides ; options 1-5 signalées « NON IMPLÉMENTÉ » ; fin d'entrée ; Ctrl+C → code 130 ; config absente / JSON invalide → code 1 sans menu ; `--version` en vrai processus |
| `test_models.py` | 4 | valeurs des énumérations ; seules les transitions OPEN→IN_PROGRESS→RESOLVED ; taux de disponibilité sans division par zéro |
| `test_architecture.py` | 5 | modules présents ; **dépendances autorisées uniquement** ; JSON valides ; en-tête CSV ; IP fictives (RFC 5737) |
| `test_inventory.py`, `test_supervision.py`, `test_logs.py`, `test_incidents.py`, `test_rapports.py` | 5 | **contrat seulement** : noms et paramètres des fonctions publiques. Aucun comportement métier n'est testé. |

Les tests « contrat » ne prouvent pas que les fonctionnalités marchent : ils empêchent seulement
qu'une signature change sans que l'équipe le sache.

## 2. Plan de recette (T01 à T31)

État : **À implémenter** = aucun test n'existe encore. Les données de démonstration correspondantes sont indiquées lorsqu'elles existent.

| ID | Cas | Données | Résultat attendu | Module | Auto. | État |
|---|---|---|---|---|---|---|
| T01 | Inventaire valide (JSON, CSV) | `data/inventory.json`, `.csv` | 4 machines valides | inventory | oui | À implémenter |
| T02 | Inventaire vide | `{"machines": []}` | message, 0 machine, pas de division par zéro | inventory | oui | À implémenter |
| T03 | Identifiant dupliqué | `srv-web-01` ×2 | 2e rejetée + anomalie | inventory | oui | À implémenter |
| T04 | IPv4 invalide | `192.0.2.300`, `999.0.2.1` | rejet + anomalie | inventory | oui | À implémenter |
| T05 | Port hors limites | `70000`, `0` | rejet + anomalie | inventory | oui | À implémenter |
| T06 | Champ obligatoire manquant | `srv-no-name` sans `name` | rejet + anomalie | inventory | oui | À implémenter |
| T07 | Fichier introuvable | chemin absent | erreur claire, code ≠ 0 | config / inventory / main | oui | **Fait pour config** ; à implémenter pour l'inventaire |
| T08 | JSON invalide | fichier tronqué | erreur claire, code ≠ 0 | config / inventory / main | oui | **Fait pour config** ; à implémenter pour l'inventaire |
| T09 | Supervision UP | `srv-web-01:80` | UP | supervision | oui | À implémenter |
| T10 | Supervision DOWN | `srv-web-01:443` | DOWN, autres services traités | supervision | oui | À implémenter |
| T11 | Supervision ERROR | `srv-db-01:5432` ; service sans scénario | ERROR | supervision | oui | À implémenter |
| T12 | Journaux SSH valides | `data/ssh.log` | événements extraits (2 formats) | logs | oui | À implémenter |
| T13 | Lignes malformées | 4 lignes dans `ssh.log` | 4 non reconnues, comptées | logs | oui | À implémenter |
| T14 | Fichier vide | fichier de 0 octet | 0 événement, pas d'erreur | logs | oui | À implémenter |
| T15 | Ordre chronologique désordonné | `203.0.113.45` | même résultat que trié | logs | oui | À implémenter |
| T16 | R1 déclenchée | `203.0.113.45` (6 échecs / 4 min 25) | 1 alerte R1 | logs | oui | À implémenter |
| T17 | R1 non déclenchée | `203.0.113.77` (5 échecs / 11 min) | aucune alerte | logs | oui | À implémenter |
| T18 | Limite exacte de fenêtre | `198.51.100.99` (5 échecs / 10 min pile) | alerte (fenêtre inclusive, à valider) | logs | oui | À implémenter |
| T19 | R2 déclenchée | `198.51.100.23` / `deploy` | 1 alerte R2 | logs | oui | À implémenter |
| T20 | R2 non déclenchée | `198.51.100.42` / `alice` | aucune alerte R2 | logs | oui | À implémenter |
| T21 | Seuils modifiés | config N=3 / N=7 | résultats différents, code inchangé | config / logs | oui | **Fait pour la lecture du seuil** ; à implémenter pour la détection |
| T22 | Déduplication des alertes | 2 analyses successives | 0 nouvelle alerte | logs / incidents | oui | À implémenter |
| T23 | Création d'incident | alerte R1 | incident OPEN, dates renseignées | incidents | oui | À implémenter |
| T24 | Transition valide | OPEN→IN_PROGRESS→RESOLVED | historique de 3 entrées | incidents | oui | À implémenter (table testée) |
| T25 | Transition interdite | OPEN→RESOLVED, RESOLVED→OPEN | `InvalidTransitionError` | incidents | oui | À implémenter (table testée) |
| T26 | Incident inexistant | `INC-9999` | `IncidentNotFoundError`, aucun incident créé | incidents | oui | À implémenter |
| T27 | Persistance après redémarrage | sauvegarde puis rechargement | incidents + historique identiques | incidents | oui | À implémenter |
| T28 | Pas de doublon d'incidents | 2 lancements | même nombre d'incidents | incidents | oui | À implémenter |
| T29 | Export CSV | rapport de supervision | CSV lisible, 1 ligne par service | rapports | oui | À implémenter |
| T30 | Export JSON et TXT | alertes + incidents | fichiers valides, résumé complet | rapports | oui | À implémenter |
| T31 | Données inédites | nouveaux fichiers dans un dossier temporaire | fonctionne sans modifier le code | tous | oui + manuel | À implémenter |

## 3. Recette manuelle (soutenance, §11)

| ID | Démonstration | État |
|---|---|---|
| M1 | R1 avec événements dans et hors fenêtre | À faire |
| M2 | R2 positive puis contre-exemple | À faire |
| M3 | Fichier vide et lignes malformées sans arrêt | À faire |
| M4 | Changer un seuil dans le JSON, relancer | À faire |
| M5 | Redémarrer et retrouver incidents + historique | À faire |
| M6 | Lancer les tests et en expliquer un en détail | Possible dès maintenant (ex. `test_threshold_boolean_rejected`) |

## 4. Journal des exécutions

| Date | Commit | Système / Python | Résultat | Par |
|---|---|---|---|---|
| 2026-11-30 | (commit de fondation) | Windows 11 / 3.13.14 | 42/42 OK | Claude (assistant IA), à confirmer par un membre |
