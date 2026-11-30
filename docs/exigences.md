# Matrice de traçabilité des exigences

Sources : **CDC** = cahier des charges ASSR Sentinel v1.0 · **S3** = support pédagogique Séance 3 ·
**INT** = décision interne ([`decisions.md`](decisions.md)).
États : **À faire** · **Préparé** (contrat, données ou structure prêts, sans code métier) · **En cours** · **Fait** (implémenté ET testé).

Dernière mise à jour : 30/11/2026 (P0-GATE).

## 1. Contraintes générales

| Exigence | Source | Module | Critère de recette | Tests | État |
|---|---|---|---|---|---|
| C1 Python ≥ 3.11, Windows / Linux / macOS | CDC §3 | tous | CI Ubuntu + Windows, Python 3.11 / 3.12 / 3.13 | CI | Préparé (CI à vérifier sur la PR) |
| C2 Interface CLI obligatoire | CDC §3, §5 | `main.py` | menu affiché | `test_cli.MenuTest` | Fait (fonctions métier non implémentées) |
| C3 Bibliothèque standard privilégiée | CDC §3 | tous | aucune dépendance | revue `pyproject.toml` | Fait |
| C4 Aucun accès réseau offensif, aucun scan, aucune authentification | CDC §3 | `supervision.py` | mode simulation uniquement | `test_unknown_supervision_mode_rejected` | Fait pour la configuration |
| C5 Données fictives, aucun secret | CDC §3 | `data/` | IP RFC 5737 | `test_demo_data_uses_documentation_ip_ranges_only` | Fait |
| C6 Fonctionnement sans Internet | CDC §3 | tous | aucune bibliothèque réseau | revue | Fait (socle) |

## 2. F1 — Inventaire et configuration

| Exigence | Source | Module | Critère de recette | Tests | État |
|---|---|---|---|---|---|
| F1.1 Charger l'inventaire JSON et CSV | CDC F1 | `inventory.py` | 3 machines valides par fichier de démo | T01 | Préparé |
| F1.2 Champs machine et service | CDC F1 | `models.py` | `Machine`, `Service` | `test_models` | Fait (structures) |
| F1.3 Configuration JSON : seuils, chemins, options | CDC F1 | `config.py` | validation clé par clé | `test_config` (20) | **Fait** |
| F1.4 Clés `default_year`, `default_timezone`, `severity` | INT-09 | `config.py` | types et valeurs validés | `test_config` | **Fait** |
| F1.5 Identifiants dupliqués | CDC F1, INT-06 | `inventory.py` | 1re occurrence valide gardée | T03, T03b | Préparé |
| F1.6 IPv4 invalides | CDC F1, INT-07 | `inventory.py` | machine rejetée | T04 | Préparé |
| F1.7 Ports hors 1-65535 | CDC F1, INT-08 | `inventory.py` | service rejeté ; machine rejetée si plus aucun service | T05, T05b, T05c | Préparé |
| F1.8 Champs manquants | CDC F1, INT-07 | `inventory.py` | machine rejetée | T06 | Préparé |
| F1.9 Invalides ignorés sans interruption + récapitulatif | CDC F1 | `inventory.py`, `main.py` | anomalies avec provenance et code | T03-T06 | Préparé |
| F1.11 Récapitulatif console limité (20 par défaut, configurable), comptes toujours affichés | INT-20 | `config.py`, `affichage.py` | `display.max_anomalies` ; total / affichées / non affichées | `DisplayConfigTest`, `AnomalySummaryTest` | **Fait** (présentation) |
| F1.10 Lister / filtrer par environnement | CDC F1, INT-11 | `inventory.py`, `main.py` | `inventory --environment` | T01 ; `test_inventory_accepts_environment_filter` (argument seulement) | Préparé |
| §6 Inventaire vide | CDC §6 | `inventory.py`, `models.py` | bilan à zéro, pas de division par zéro | T02 ; `test_availability_rate_without_services…` | Préparé (calcul sûr fait) |
| §6 Fichier introuvable / JSON invalide → code non nul | CDC §6, INT-11/12 | `config.py`, `inventory.py`, `main.py` | message + code 1 | T07, T08 ; `test_cli.ConfigErrorsTest` | Fait pour la configuration ; Préparé pour l'inventaire |

## 3. F2 — Supervision simulée

| Exigence | Source | Module | Critère de recette | Tests | État |
|---|---|---|---|---|---|
| F2.1 Lire UP/DOWN/ERROR (date, machine, port) | CDC F2 | `supervision.py` | résultats associés aux services | T09-T11 | Préparé (données) |
| F2.2 Simulation sans réseau, scénario remplaçable | CDC F2 | `supervision.py`, `config.py` | chemin configurable | T31 | Préparé |
| F2.3 Bilan par machine et global | CDC F2 | `supervision.py`, `models.py` | compteurs | T09-T11 | Préparé (`StatusCounts` fait) |
| F2.4 Résultat le plus récent ; ex aequo → le plus défavorable ; absent → ERROR | INT-03/04/05 | `supervision.py` | déterministe | T11, T11b | Préparé |
| §6 Service inaccessible, autres traités | CDC §6 | `supervision.py` | | T10, T11 | Préparé |
| F2.5 Contrôles TCP réels | CDC F2 (facultatif) | — | cibles autorisées | — | Hors périmètre |

## 4. F3 — Journaux SSH

| Exigence | Source | Module | Critère de recette | Tests | État |
|---|---|---|---|---|---|
| F3.1 Un ou plusieurs fichiers | CDC F3 | `logs.py` | `logs.paths` liste | T12 | Préparé |
| F3.2 Date, compte, IP, type | CDC F3 | `logs.py` | `SshEvent` | T12 | Préparé |
| F3.3 Plusieurs formats | CDC F3, INT-21 | `logs.py` | syslog (jour sur un chiffre compris), ISO 8601 ; messages M1 à M5 ; IPv4/IPv6 | T12 | Préparé (spécification et données) |
| F3.4 Lignes non reconnues comptabilisées | CDC F3 | `logs.py` | `UNRECOGNIZED_LINE` | T13 | Préparé (données) |
| F3.5 Échecs par IP / compte, top 3 | CDC F3 | `logs.py` | | T12 | Préparé |
| F3.6 R1 configurable, fenêtre inclusive | CDC F3, INT-01 | `logs.py` | seuil exact, seuil − 1, fenêtre exacte, dépassement | T16, T16a, T17, T18a, T18b, T21 | Préparé (config faite) |
| F3.7 R2 configurable | CDC F3 | `logs.py` | positif + contre-exemple | T19, T20, T21 | Préparé |
| F3.8 Pas d'alertes dupliquées, méthode documentée | CDC F3, INT-14/15 | `logs.py`, `incidents.py` | `event_id` / `alert_id` stables ; R2 jamais fusionnée entre comptes différents ; limites écrites | T22 à T22h | Préparé (méthode documentée) |
| F3.9 Malformées, désordre, fichiers vides | CDC F3, §6 | `logs.py` | pas d'arrêt | T13, T14, T15 | Préparé |

## 5. F4 — Alertes et incidents

| Exigence | Source | Module | Critère de recette | Tests | État |
|---|---|---|---|---|---|
| F4.1 Alerte : id, règle, date, IP, gravité, description | CDC F4 | `models.py` | `Alert` | `test_models` | Fait (structure) |
| F4.2 Alerte → incident (au plus un par alerte) | CDC F4 | `incidents.py` | | T23, T28 | Préparé |
| F4.3 Lister, ouvrir un incident | CDC F4 | `incidents.py`, `main.py` | menu 4 / `incidents` | T23 | Préparé |
| F4.4 OPEN → IN_PROGRESS → RESOLVED | CDC F4 | `models.py`, `incidents.py` | `ALLOWED_TRANSITIONS` | T24 ; `test_only_forward_transitions_are_allowed` | Préparé (table faite) |
| F4.5 Identifiants inexistants refusés | CDC F4, §6 | `incidents.py` | aucun incident implicite | T26 | Préparé |
| F4.6 Transitions interdites refusées | CDC F4 | `incidents.py` | | T25 | Préparé |
| F4.7 Dates de création et de modification | CDC F4 | `models.py` | `created_at`, `updated_at`, `history` | T24 | Préparé (structure) |

## 6. F5 — Sauvegarde et rapports

| Exigence | Source | Module | Critère de recette | Tests | État |
|---|---|---|---|---|---|
| F5.1 Sauvegarder / recharger les incidents | CDC F5 | `incidents.py` | | T27 | Préparé |
| F5.2 Données existantes non perdues | CDC F5, INT-17 | `incidents.py` | écriture atomique, fichier corrompu non écrasé | T27, T27b | Préparé (méthode documentée) |
| F5.3 Export CSV supervision | CDC F5 | `rapports.py` | | T29 | Préparé |
| F5.4 Export JSON alertes et incidents | CDC F5 | `rapports.py` | | T30 | Préparé |
| F5.5 Résumé texte console | CDC F5 | `rapports.py`, `main.py` | | T30 | Préparé |
| F5.6 Pas de doublons d'incidents | CDC F5, §6 | `incidents.py` | | T28 | Préparé |

## 7. F6 — Interface et intégration

| Exigence | Source | Module | Critère de recette | Tests | État |
|---|---|---|---|---|---|
| F6.1 Menu : charger, superviser, analyser, incidents, exporter | CDC F6, §5 | `main.py` | 5 options + quitter | `test_cli.MenuTest` | Fait (routage ; fonctions non implémentées) |
| F6.2 Messages compréhensibles, pas de plantage | CDC F6 | `main.py` | saisie invalide, EOF, Ctrl+C, config absente | `test_cli` | Fait (socle) |
| F6.3 Chemins configurables | CDC F6, INT-02 | `config.py`, `main.py` | `--config`, chemins JSON, autre répertoire courant | `test_relative_paths…`, `test_works_from_another_working_directory` | Fait |
| F6.4 Code lisible et modulaire | CDC F6 | tous | dépendances contrôlées | `test_architecture` | Fait (socle) |
| F6.5 Mode commandes, codes de sortie 0/1/2/3/130 ; exception imprévue sans trace brute | INT-11/12 | `main.py` | | `test_cli.CommandModeTest` | Fait (routage) |
| F6.7 Fichiers de configuration avec BOM acceptés ; chemins et fuseaux invalides refusés | INT-23, CDC §11 | `config.py` | | ANO-P0-002 à 004 | **Fait** |
| F6.8 Intégration parallèle sans conflit (zones par lot, fichiers communs coordonnés) | INT-22, CDC §8 | `main.py`, `docs/missions/` | | `test_registered_handler_receives_options…` | Préparé |
| F6.6 Affichage lisible (bannière, tableaux, statuts, couleurs facultatives, sortie redirigée correcte) | INT-18/19 | `affichage.py`, `main.py` | | `test_affichage`, ANO-P0-001 | Fait (socle) |

## 8. Exigences méthodologiques du support S3

| Exigence | Source | Élément du dépôt | Vérification | État |
|---|---|---|---|---|
| Modules séparés, imports sans effet de bord, bloc `__main__` | S3 §1 | `src/`, `main.py` | `test_imports_have_no_visible_side_effect`, `test_main_runs_only_under_name_guard` | Fait |
| Pas d'`input()` dans la logique métier | S3 §1 | `src/` | `test_business_modules_never_print_nor_ask_input` | Fait |
| Pas de nom de module masquant la bibliothèque standard | S3 §1 | `src/`, `main.py` | `test_no_module_shadows_the_standard_library` | Fait |
| Exercices dans un dossier séparé `demo_assr` | S3 « Préparation » | `docs/guide-demo-assr.md`, `.gitignore` | guide ; dossier exclu | Préparé (exercices à faire par les étudiants) |
| Contrôle TCP uniquement sur localhost / cibles autorisées | S3 §2 | supervision simulée | `supervision.mode` = `simulation` | Fait |
| Tests `unittest` nominaux, limites, erreurs ; pas d'`assert` en production | S3 §3 | `tests/`, `plan-de-tests.md` | revue | Fait (socle) ; À faire (métier) |
| Débogueur VS Code, lecture de traceback | S3 §4 | `docs/guide-debug-python.md`, `.vscode/` | | Préparé |
| Sentinel Crash Test (10 cas) | S3 §5 | `docs/sentinel-crash-test.md` | exécution réelle | Préparé (0/10 testé) |
| Une anomalie réelle corrigée et retestée | S3 §5 | `docs/journal-anomalies.md` (ANO-P0-001 à 006) | tests de non-régression, échec prouvé sans correctif | Fait (à expliquer par un membre) |
| 10 questions de préparation, bilan | S3 §6 | `docs/preparation-soutenance.md` | | Préparé |
| Démonstration sur un jeu de données différent | S3 §6, CDC §11 | T31 | | À faire |

## 9. Livrables (CDC §10)

| Livrable | Emplacement | État |
|---|---|---|
| Code exécutable, configuration d'exemple, données fictives | racine, `data/` | Préparé |
| README | `README.md` | Préparé (mis à jour à chaque phase) |
| Documentation technique 2-3 pages | `docs/architecture.md`, `formats-donnees.md`, `contracts.md` | Préparé (à condenser pour la remise) |
| Plan de tests ≥ 10 cas, 5 automatisés, résultats | `docs/plan-de-tests.md` | Préparé |
| Rapports exemples CSV / JSON / TXT générés | `docs/exemples/` | À faire (dossier prêt, vide) |
| Journal d'équipe + IA | `docs/journal-equipe.md`, `docs/transparence-ia.md` | Préparé |
| Soutenance ≤ 6 diapositives | `docs/preparation-soutenance.md` (plan) | À faire |
