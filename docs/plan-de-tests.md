# Plan de tests

Exigences : **CDC** §10 — au moins 10 cas de recette dont 5 automatisés ; **S3** §3 — tests nominaux,
limites et d'erreur, chaque test comparant un résultat réel à un résultat attendu.
Objectif interne (**INT**) : au moins 30 tests **métier** pertinents.

Commande : `python -m unittest discover -s tests -v` (depuis la racine du dépôt). Outil : `unittest` (bibliothèque standard).
`assert` n'est jamais utilisé pour valider des saisies en production.

> **Important.** Les tests existants valident le **socle** (configuration, interface, structure,
> contrats). **Aucun ne valide les fonctionnalités métier F1 à F5**, qui ne sont pas encore implémentées.

## 1. Tests existants par catégorie

Exécution du 30/11/2026, Windows 11, Python 3.13.14 : **86 tests, 86 réussis, 0 échec, 0 ignoré**
(42 à la fin de la Phase 0, 68 après P0-FINAL, 86 après P0-GATE).

| Catégorie | Nb | Fichiers / classes | Ce qui est vérifié |
|---|---|---|---|
| Fonctionnels **métier** (F1-F5) | **0** | — | à écrire par les lots A à D (§2) |
| Fonctionnels socle (interface, présentation, modèles) | 33 | `test_cli.MenuTest` (6), `test_cli.CommandModeTest` (9), `test_affichage` (14), `test_models` (4) | menu, choix invalides, EOF, Ctrl+C, erreur métier affichée, commandes « non implémentées » (code 3), traitement enregistré (options, code), erreur métier en commande (code 1), arguments invalides (code 2), tableaux, couleurs, récapitulatif des anomalies (INT-20), transitions, taux sans division par zéro |
| Configuration | 28 | `test_config` (25), `test_cli.ConfigErrorsTest` (3) | config valide ; fichier absent ; JSON invalide ; clés manquantes ; types ; bornes ; booléen refusé ; NaN ; fuseaux ; chemins relatifs ; seuil modifié lu ; `display.max_anomalies` ; codes de sortie 1 |
| Structurels | 10 | `test_architecture` | dépendances autorisées ; pas de `print`/`input` dans `src/` ; imports sans effet de bord ; bloc `__main__` ; pas de nom de module standard ; version cohérente ; données de démonstration ; IP fictives |
| Contrat | 5 | `test_inventory`, `test_supervision`, `test_logs`, `test_incidents`, `test_rapports` | noms et paramètres des fonctions publiques — **ne prouvent aucun comportement** |
| Intégration (vrai processus) | 2 | `test_cli.RealProcessTest` | `--version` ; lancement depuis un autre répertoire courant |
| Non-régression | 8 | ANO-P0-001 : `RealProcessTest.test_redirected_output_is_valid_utf8`, `OutputEncodingTest` (3) ; ANO-P0-002 à 005 : `test_file_with_utf8_bom_is_accepted`, `test_path_with_control_character_rejected`, `test_offset_limits`, `test_unexpected_error_in_command_mode_does_not_crash` | chacun **échoue** quand la correction est retirée (preuves : `journal-anomalies.md`) |
| **Total** | **86** | | |

Les tests de l'interface ne dépendent plus de l'état « non implémenté » (ANO-P0-006) : ils restent valables
quand un lot enregistre son traitement, et sont ignorés (`skip`) — jamais réussis à vide — quand plus aucune
commande n'est non implémentée.

Types de cas (S3) parmi ces 86 tests : nominaux (ex. `test_repository_config_is_valid`), limites
(ex. `test_threshold_zero_rejected`, `test_empty_table_shows_message`), erreur (ex. `test_invalid_json_reports_line`).

## 2. Plan de recette métier (T01 à T31)

État : **À implémenter** = aucun test n'existe encore. Catégorie : F = fonctionnel, E = erreur, L = limite, I = intégration, NR = non-régression.

| ID | Cas | Type | Données | Résultat attendu | Module | État |
|---|---|---|---|---|---|---|
| T01 | Inventaire valide (JSON et CSV) | F | `data/inventory.json`, `.csv` | 3 machines valides dans chaque fichier | inventory | À implémenter |
| T02 | Inventaire vide | L | `{"machines": []}` | message, 0 machine, pas de division par zéro | inventory | À implémenter |
| T03 | Identifiant dupliqué | E | `srv-web-01` ×2 | 1re occurrence valide gardée, 2e `DUPLICATE_ID` | inventory | À implémenter |
| T03b | Doublon dont la 1re occurrence est invalide | L | fichier temporaire | la 2e occurrence (valide) est gardée | inventory | À implémenter |
| T04 | IPv4 invalide | E | `192.0.2.300`, `999.0.2.1` | machine rejetée, `INVALID_IP` | inventory | À implémenter |
| T05 | Port hors limites | E/L | `70000`, `0`, `1`, `65535` | 0 et 70000 rejetés ; 1 et 65535 acceptés | inventory | À implémenter |
| T05b | Service invalide parmi des services valides | L | fichier temporaire | seul le service rejeté, machine gardée | inventory | À implémenter |
| T05c | Machine sans service valide | L | `pc-admin-01`, `srv-bad-port` | machine rejetée, `NO_VALID_SERVICE` | inventory | À implémenter |
| T06 | Champ obligatoire manquant | E | `srv-no-name` | machine rejetée, `MISSING_FIELD` | inventory | À implémenter |
| T07 | Fichier introuvable | E | chemin absent | `InventoryError` ; commande `inventory` → code 1 | inventory / main | **Fait pour la config** ; à implémenter pour l'inventaire |
| T08 | JSON invalide | E | fichier tronqué | `InventoryError` ; code 1 | inventory / main | **Fait pour la config** ; à implémenter pour l'inventaire |
| T09 | Supervision UP | F | `srv-web-01:80` | UP | supervision | À implémenter |
| T10 | Supervision DOWN | F | `srv-web-01:443` | DOWN, autres services traités | supervision | À implémenter |
| T11 | Supervision ERROR / service sans scénario | F/E | `srv-db-01:5432` ; service absent du scénario | ERROR (+ `MISSING_SCENARIO`) | supervision | À implémenter |
| T11b | Résultats multiples et ex aequo | L | `srv-test-01:8080` ; fichier temporaire | le plus récent ; à égalité, ERROR > DOWN > UP | supervision | À implémenter |
| T12 | Journaux SSH valides | F | `data/ssh.log` | événements extraits (syslog, jour sur un chiffre, ISO 8601 ; messages M1 à M4 ; IPv6) ; ligne dupliquée légitime comptée 2 fois ; `Invalid user` (M5) ignorée et comptée | logs | À implémenter |
| T13 | Lignes malformées | E | 5 lignes de `ssh.log` | 5 `UNRECOGNIZED_LINE` | logs | À implémenter |
| T14 | Fichier vide | L | 0 octet | 0 événement, 0 alerte, pas d'erreur | logs | À implémenter |
| T15 | Événements désordonnés | L | `203.0.113.45` ; même fichier mélangé | résultat identique à la version triée | logs | À implémenter |
| T16 | R1 déclenchée | F | `203.0.113.45` (6 échecs / 4 min 25 s) | 1 alerte R1 | logs | À implémenter |
| T16a | R1 seuil exact (N échecs) | L | 5 échecs en 3 min | 1 alerte | logs | À implémenter |
| T17 | R1 seuil − 1 | L | `203.0.113.77` (4 échecs par fenêtre de 10 min) | aucune alerte | logs | À implémenter |
| T18a | R1 fenêtre exacte (M min pile) | L | `198.51.100.99` (08:30:00 → 08:40:00) | alerte (fenêtre inclusive, INT-01) | logs | À implémenter |
| T18b | R1 dépassement de fenêtre (M min + 1 s) | L | fichier temporaire | aucune alerte | logs | À implémenter |
| T19 | R2 déclenchée | F | `198.51.100.23` / `deploy` | 1 alerte R2 | logs | À implémenter |
| T20 | R2 contre-exemple | L | `198.51.100.42` / `alice` | aucune alerte R2 | logs | À implémenter |
| T21 | Seuils modifiés | F | config N=3 / N=7 | détection différente, code inchangé | config / logs | **Lecture du seuil faite** ; détection à implémenter |
| T22 | Réanalyse du même fichier | NR | 2 analyses de `ssh.log` | 0 nouvel événement, 0 nouvelle alerte | logs / incidents | À implémenter |
| T22a | Fichiers partiellement redondants | NR | `ssh.log` + copie partielle (rotation) | événements communs dédupliqués, pas d'alerte en double | logs | À implémenter |
| T22b | Ajout d'événements antérieurs | NR | fichier complété en tête | R2 : même `alert_id` ; R1 : rapprochée, pas de doublon | logs / incidents | À implémenter |
| T22c | Lignes identiques légitimes | L | 2 lignes identiques dans un fichier | 2 événements ; peuvent faire atteindre le seuil | logs | À implémenter |
| T22d | R2, même IP, **comptes différents** | NR | succès après N échecs pour `deploy` et pour `alice`, même IP | **2** alertes R2 distinctes, jamais fusionnées | logs / incidents | À implémenter |
| T22e | R2, même compte, **IP différentes** | NR | `deploy` depuis deux IP | 2 alertes R2 distinctes | logs / incidents | À implémenter |
| T22f | R2, deux succès distincts après les mêmes échecs | NR | succès à 09:04 et 09:06 | 2 alertes R2 | logs / incidents | À implémenter |
| T22g | R1, comptes différents dans une même rafale | L | 5 échecs, 5 comptes, même IP | 1 alerte R1 | logs | À implémenter |
| T22h | Modification des seuils entre deux analyses | NR | N=5 puis N=3 | alertes existantes conservées ; rafale déjà alertée non recréée ; nouvelle rafale ajoutée | logs / incidents | À implémenter |
| T23 | Création d'incident | F | alerte R1 | incident OPEN, dates renseignées | incidents | À implémenter |
| T24 | Transition valide | F | OPEN→IN_PROGRESS→RESOLVED | historique complet, `updated_at` modifié | incidents | À implémenter (table testée) |
| T25 | Transition interdite | E | OPEN→RESOLVED, RESOLVED→OPEN | `InvalidTransitionError`, incident inchangé | incidents | À implémenter (table testée) |
| T26 | Incident inexistant | E | `INC-9999` | `IncidentNotFoundError`, aucun incident créé | incidents | À implémenter |
| T27 | Persistance après redémarrage | I | sauvegarde puis rechargement | incidents + historique identiques | incidents | À implémenter |
| T27b | Fichier de persistance corrompu | E | JSON tronqué | `PersistenceError`, fichier **non écrasé** | incidents | À implémenter |
| T28 | Pas de doublon d'incidents | NR | 2 lancements | même nombre d'incidents | incidents | À implémenter |
| T29 | Export CSV | F | rapport de supervision | CSV lisible, 1 ligne par service | rapports | À implémenter |
| T30 | Export JSON et TXT | F | alertes + incidents | fichiers valides, résumé complet | rapports | À implémenter |
| T31 | Données inédites | I | second jeu de données (S3 : différent du développement) | fonctionne sans modifier le code | tous | À implémenter |

## 3. Recette manuelle

- Fiche officielle S3 : [`sentinel-crash-test.md`](sentinel-crash-test.md) (10 cas, tous « Non testé » à ce jour).
- Démonstrations CDC §11 : R1 dans/hors fenêtre, R2 positive/contre-exemple, fichier vide et lignes malformées,
  changement de seuil, redémarrage, explication d'un test — préparées dans [`preparation-soutenance.md`](preparation-soutenance.md).

## 4. Journal des exécutions

| Date | Commit | Système / Python | Résultat | Par |
|---|---|---|---|---|
| 30/11/2026 | `b67d788` (Phase 0) | Windows 11 / 3.13.14 | 42/42 OK | Claude (assistant IA) |
| 30/11/2026 | `fe10771` (P0-FINAL) | Windows 11 / 3.13.14 | 68/68 OK | Claude (assistant IA) |
| 30/11/2026 | `fe10771` (P0-FINAL) | CI Ubuntu / Windows × 3.11 / 3.12 / 3.13 | 12/12 jobs OK (push + PR) | GitHub Actions |
| 30/11/2026 | commit P0-GATE | Windows 11 / 3.13.14 | 86/86 OK | Claude (assistant IA) |

Aucune exécution par un membre de l'équipe n'est encore consignée.
