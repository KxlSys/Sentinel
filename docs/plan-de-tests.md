# Plan de tests

Exigences : **CDC** §10 — au moins 10 cas de recette dont 5 automatisés ; **S3** §3 — tests nominaux,
limites et d'erreur. Outil : `unittest` (bibliothèque standard).

```bash
python -m unittest discover -s tests -v      # depuis la racine du dépôt
```

## 1. Résultat

Version 1.0.0 (30/11/2026, Windows 11, Python 3.13.14, et CI Ubuntu / Windows × Python 3.11 à 3.13) :
**174 tests, 174 réussis, 0 ignoré, 0 échec.**

Les deux tests qui vérifiaient l'affichage « NON IMPLÉMENTÉ » étaient ignorés depuis que toutes les commandes
existent : ils ont été remplacés par **un** test qui retire temporairement un traitement pour vérifier ce
mécanisme (code de sortie 3) — `CommandModeTest.test_command_without_handler_reports_not_implemented_with_exit_3`.

**Version 1.1.0** : 189 tests — 174 de la v1.0.0 + 15 tests de l'interface web (`tests/test_web.py` :
pages et chiffres réels, filtre, actions, CSRF, transitions, identifiants inconnus, rapports, réglages
valides et invalides, fichier de réglages corrompu, pages d'erreur 400 / 403 / 404 / 405 / 500, en-têtes
de sécurité, isolation des données web). Avec Flask : 189 réussis. Sans Flask : 174 réussis, 15 ignorés.

**Version 1.2.0** : 214 tests — les 15 tests web sont adaptés au nouveau fonctionnement (résultats rangés par jeu de données, analyse puis enregistrement en deux temps) et 25 sont ajoutés (détail en § 2 bis). Avec Flask : 214 réussis. Sans Flask : 174 réussis, 40 ignorés.

**Version 1.2.1** : 223 tests — 9 tests de non-régression des anomalies d'audit ANO-AUDIT-001 à 003 (`docs/journal-anomalies.md`). Avec Flask : 223 réussis. Sans Flask : 180 réussis, 43 ignorés — avec `python -m unittest discover -s tests` comme avec `python -m unittest` seul. Le tableau ci-dessous donne les nombres de la v1.2.1.

| Fichier | Nb | Ce qui est testé |
|---|---|---|
| `test_inventory.py` | 22 | F1 : fichiers de démo JSON / CSV, inventaire vide, doublons, IP invalides, bornes de port, port écrit en texte (dont « ² »), service rejeté seul, machine sans service, champ manquant, fichier absent, JSON invalide, BOM, CSV avec identifiant en double, CSV vide (en-tête seul), filtre |
| `test_supervision.py` | 11 | F2 : UP / DOWN / ERROR, résultat le plus récent, résultats contradictoires, service sans scénario, cible inconnue, inventaire vide, fichier absent / invalide, fuseau |
| `test_logs.py` | 26 | F3 : formats reconnus, lignes malformées, fichier vide, R1 (seuil exact, seuil − 1, fenêtre exacte, dépassement d'une seconde, désordre, changement de seuil), R2 (positif, contre-exemple, autre compte, autre IP, deux succès), déduplication (relecture, fichiers redondants, lignes identiques, fichier renommé) |
| `test_incidents.py` | 17 | F4 / F5 : création, pas de doublon, transitions valides et interdites, incident inconnu, numérotation, persistance après redémarrage, fichier corrompu non écrasé, identifiant mal formé, écriture atomique, fusion des alertes (réanalyse, comptes différents, événements antérieurs, changement de seuil) |
| `test_rapports.py` | 6 | F5 : CSV, JSON, résumé TXT, résumé sans données, limite d'affichage |
| `test_cli.py` | 35 | F6 : menu, saisies invalides, Ctrl+C, fin d'entrée, codes de sortie, configuration absente / invalide, **10 parcours complets** (analyse répétée, incidents après redémarrage, rapport, fichier absent, log vide, sous-menu incidents avec saisies invalides, référence « ² », identifiant `INC-ABC`), **jeu de données inédit** (T31), non-régression UTF-8 |
| `test_config.py` | 28 | configuration : types, bornes, booléens refusés, chemins, fuseaux, BOM |
| `test_affichage.py` | 20 | tableaux (alignés même colorés), bannière, couleurs des statuts et gravités, messages, récapitulatif des anomalies |
| `test_architecture.py` | 11 | dépendances entre modules, découverte des tests sans Flask, pas de `print` / `input` dans les modules métier, imports sans effet de bord, données fictives |
| `test_models.py` | 4 | valeurs imposées par le cahier des charges, transitions autorisées |

## 2. Cas de recette (T01 à T31)

| ID | Cas | Attendu | Test(s) | État |
|---|---|---|---|---|
| T01 | Inventaire valide JSON / CSV | 3 machines valides | `test_t01_…` | ✅ |
| T02 | Inventaire vide | 0 machine, pas d'erreur | `test_t02_…`, `test_empty_inventory_has_no_division_by_zero` | ✅ |
| T03 | Identifiant dupliqué | 1re occurrence valide gardée | `test_t03_…`, `test_t03b_…` | ✅ |
| T04 | IPv4 invalide | machine rejetée | `test_t04_…` | ✅ |
| T05 | Port hors limites | 0 et 70000 rejetés, 1 et 65535 acceptés | `test_t05_…`, `test_t05b_…`, `test_t05c_…` | ✅ |
| T06 | Champ manquant | machine rejetée, traitement continué | `test_t06_…` | ✅ |
| T07 | Fichier introuvable | erreur claire, code 1 | `test_t07_…`, `test_missing_inventory_gives_exit_1` | ✅ |
| T08 | JSON invalide | erreur claire, code 1 | `test_t08_…` | ✅ |
| T09-T11 | Supervision UP / DOWN / ERROR | statuts et bilans corrects | `test_t09_t10_t11_statuses`, `test_t11_…`, `test_t11b_…` | ✅ |
| T12 | Journaux valides | 34 événements sur la démo | `test_t12_demo_log`, `test_supported_formats` | ✅ |
| T13 | Lignes malformées | comptées, listées | `test_t13_…` | ✅ |
| T14 | Fichier vide | 0 événement, 0 alerte | `test_t14_…` | ✅ |
| T15 | Lignes désordonnées | même alerte | `test_t15_…` | ✅ |
| T16-T18 | R1 : déclenchée, seuil exact, seuil − 1, fenêtre exacte, dépassement | alerte / pas d'alerte | `test_t16_…` à `test_t18b_…` | ✅ |
| T19-T20 | R2 positif et contre-exemple | alerte / pas d'alerte | `test_t19_…`, `test_t20_…` | ✅ |
| T21 | Seuils modifiés | détection différente | `test_t21_…`, `test_changed_threshold_is_taken_into_account` | ✅ |
| T22 | Analyse répétée, fichiers redondants, événements antérieurs, comptes différents | pas de doublon, pas de fusion abusive | `test_t22_…` à `test_t22h_…` | ✅ |
| T23-T26 | Incidents : création, transitions, interdites, inconnu | conformes à F4 | `test_t23_…` à `test_t26_…` | ✅ |
| T27 | Redémarrage | incidents et historique retrouvés | `test_t27_…`, `test_incident_workflow_survives_restart` | ✅ |
| T28 | Pas de doublon d'incident | refus | `test_t28_…` | ✅ |
| T29-T30 | Rapports CSV, JSON, TXT | fichiers cohérents | `test_t29_…`, `test_t30_…`, `test_report_creates_three_files` | ✅ |
| T31 | **Données inédites** (`donnees_inedites/`, R2 = 3, fuseau +01:00, CSV) | fonctionne sans modifier le code | `UnseenDataTest.test_expected_results` | ✅ |

## 2 bis. Interface web v1.2 (`tests/test_web.py`, 43 tests en v1.2.1)

| Domaine | Cas vérifiés | Classe |
|---|---|---|
| Pages et filtres | 10 pages avec chiffres du moteur, états vides, filtres et valeurs refusées (400), en-têtes de sécurité, affichage mobile déclaré | `PagesTest` |
| Supervision / analyse | CSRF obligatoire, supervision horodatée + KPI, résultat déterministe, analyse puis enregistrement sans doublon, analyse absente ou obsolète refusée, supervision obsolète, action « tout actualiser » | `SupervisionAnalyseTest` |
| Alertes / incidents | conversion unique, transitions, identifiants inconnus (404), rapports et téléchargement restreint, 4 créations **concurrentes** → INC-0001 à INC-0004 | `AlertesIncidentsTest` |
| Imports | CSV / JSON / log valides avec aperçu, fichier invalide rejeté sans remplacer l'actif, extension / binaire / non UTF-8 / type inconnu / > 1 Mio refusés, limite 413, CSRF, traversée de chemin et balises dans le nom neutralisées, `data/` inchangé, port « ² » → anomalie (pas d'erreur 500), aucun fichier orphelin | `ImportTest` |
| Jeux de données | changement → indicateurs différents, isolation des alertes, jeu importé incomplet refusé, traitement complet du jeu importé, persistance après redémarrage, reprise v1.1 | `JeuxTest` |
| Historique | succès / échec réels, 50 dernières, écritures concurrentes | `HistoriqueTest` |
| Erreurs et réglages | pages d'erreur 400 / 403 / 404 / 405 / 500, identifiant d'incident `INC-ABC` (400, fichier inchangé), réglages valides / invalides / propres à chaque jeu / fichier corrompu | `ErrorPagesTest`, `SettingsTest` |

## 3. Recette manuelle

Fiche officielle S3 : [`sentinel-crash-test.md`](sentinel-crash-test.md) — 10 cas exécutés, 10 OK.

## 4. Journal des exécutions

| Date | Version | Système / Python | Résultat | Par |
|---|---|---|---|---|
| 30/11/2026 | fondations `598df77` | Windows 11 / 3.13.14 et CI | 86/86 | Claude (IA) |
| 30/11/2026 | `feature/core` (`640231a`) | Windows 11 / 3.13.14 et CI 12/12 | 164 OK, 2 ignorés | Claude (IA) |
| 30/11/2026 | `feature/core` (`4ce0ed4`) | Windows 11 / 3.13.14 et CI 12/12 | 173 OK, 2 ignorés | Claude (IA) |
| 30/11/2026 | **v1.0.0** | Windows 11 / 3.13.14 et CI | 174 OK | Claude (IA) |
| 01/12/2026 | `feature/interactive-web` (v1.2.0.dev0) | Windows 11 / 3.13.14, avec et sans Flask | 214 OK (sans Flask : 174 OK, 40 ignorés) | Claude (IA) |
| 01/12/2026 | **v1.2.0** (contrôles de livraison, `docs/audit-v1.2.md`) | Windows 11 / 3.13.14 et CI 6/6 | 214 OK, 32/32 contrôles | Claude (IA) |
| 01/12/2026 | démonstration navigateur v1.2 (15 étapes) | Chrome sans interface + waitress, redémarrage réel | 15/15, aucune erreur JS ni CSP | Claude (IA) |
| 05/12/2026 | **v1.2.1** préparée (`b8a60e6`, PR #7) | Windows 11 / 3.13, avec et sans Flask, et CI 12/12 | 223 OK (sans Flask : 180 OK, 43 ignorés), avec `discover -s tests` et `python -m unittest` ; Crash Test 10/10 ; données inédites 6/6 ; corrections 12/12 ; contrôles de livraison 32/32 ; waitress 127.0.0.1 : pages 200, import « ² » → anomalie, `INC-ABC` → 400 | Claude (IA) |

Aucune exécution par un membre de l'équipe n'est encore consignée.
