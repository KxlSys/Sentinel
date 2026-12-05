# 01 — Conformité au cahier des charges

Version auditée : **1.2.0**, commit `60ff185` ; **mise à jour v1.2.1** (anomalies d'audit corrigées, références de lignes revues). Statuts : **CONFORME** / **PARTIELLEMENT CONFORME** /
**NON CONFORME** / **NON APPLICABLE** / **NON VÉRIFIÉ**.
« Preuve d'exécution » = commande **rejouée pendant l'audit** (05/12/2026) sur une copie des données
(les sorties complètes sont dans `12-SCENARIO-DEMONSTRATION.md`).

Rappel CDC §3 : « Interface en ligne de commande **obligatoire** ; interface graphique ou web **facultative** et non
valorisée au détriment du socle. » Toutes les preuves ci-dessous sont donc faites **en ligne de commande**.

## F1 — Inventaire et configuration (obligatoire)

| Exigence (CDC §4 F1) | Réalisation | Fichier / fonction (lignes) | Test | Preuve d'exécution | Statut |
|---|---|---|---|---|---|
| Charger un inventaire CSV **ou** JSON | les deux formats convertis vers la même forme | `src/inventory.py` `load_inventory` (36-57), `_records_from_json` (82), `_records_from_csv` (94) | `test_t01_json_and_csv_demo_files_give_the_same_valid_machines` | `inventory` sur `inventaire.csv` inédit : 4 machines valides | CONFORME |
| Identifiant, nom, IPv4 valide, environnement production/test, services (nom, port, délai) | dataclasses `Machine`, `Service` ; validation | `src/models.py` `Service` (103), `Machine` (112) ; `inventory._validate` (127) | `test_t04_…`, `test_unknown_environment` | anomalie `INVALID_ENVIRONMENT` pour `preprod` | CONFORME |
| Configuration JSON : seuils, chemins de sortie, options | `config.json` validé clé par clé | `src/config.py` `load_config` (73), `parse_config` (99) | `tests/test_config.py` (28 tests) | `--config donnees_inedites/config.json` | CONFORME |
| Signaler doublons, IP invalides, ports hors 1–65535, champs manquants | codes `DUPLICATE_ID`, `INVALID_IP`, `INVALID_SERVICE`, `MISSING_FIELD` | `_validate` (141-172), `_parse_service` (188) | `test_t03_…`, `test_t04_…`, `test_t05_port_bounds`, `test_t06_…` | 6 anomalies listées (jeu inédit) | CONFORME |
| Ignorer proprement les enregistrements invalides **sans interrompre** le traitement ; récapitulatif | `continue` après chaque rejet ; `format_anomalies` | `_validate` (134-176) ; `src/affichage.py` `format_anomalies` (173) | `test_t06_missing_field_rejects_machine_and_processing_continues`, `test_t05d_port_written_as_text_csv` | 4 machines gardées, 6 rejetées | CONFORME (réserve ANO-AUDIT-002 levée en v1.2.1) |
| Lister et filtrer par environnement | `filter_by_environment` ; option `--environment` | `inventory.py` (71) ; `main.py` (102-104) | `test_filter_by_environment`, `test_inventory_accepts_environment_filter` | `inventory --environment test` → 1 machine | CONFORME |

## F2 — Supervision simulée (obligatoire)

| Exigence | Réalisation | Fichier / fonction | Test | Preuve | Statut |
|---|---|---|---|---|---|
| Lire UP/DOWN/ERROR depuis un scénario JSON avec date, machine, port | `load_scenarios`, `_parse_entry` | `src/supervision.py` (26-50, 95-116) | `test_t09_t10_t11_statuses`, `test_timestamp_without_timezone_uses_default` | `supervision` : 7 services | CONFORME |
| Bilan par machine **et** global | `StatusCounts` par machine + `overall` | `run_simulation` (53-87) ; `models.StatusCounts` (148) | `test_summaries` | M01 67 %, … ; global 43 % | CONFORME |
| Mode simulation obligatoire, **sans réseau** | aucun import `socket` dans `src/` ; seul mode accepté : `simulation` | `config.py` `SUPPORTED_SUPERVISION_MODES` (l. 31) | `test_unknown_supervision_mode_rejected` | titre « aucun accès réseau » | CONFORME |
| Scénario remplaçable **sans changer le code** | chemin dans `config.json` (`supervision.scenario_path`) | `config.py` (142-144) | `UnseenDataTest.test_expected_results` | jeu inédit : autre scénario, même code | CONFORME |
| Contrôles TCP réels | **non réalisés** | — | — | — | **NON APPLICABLE** (facultatif : « Les contrôles TCP réels sont facultatifs », CDC F2 et §15) |
| Service inaccessible : DOWN/ERROR, les autres continuent (§6) | service sans résultat → ERROR + anomalie ; boucle continue | `run_simulation` (74-79) | `test_t11_service_without_scenario_is_error` | M04 dns → ERROR | CONFORME |

## F3 — Analyse des journaux SSH (obligatoire)

| Exigence | Réalisation | Fichier / fonction | Test | Preuve | Statut |
|---|---|---|---|---|---|
| Lire un ou plusieurs fichiers | `parse_files(paths, …)` | `src/logs.py` (63-101) | `test_t22a_partially_redundant_files` | 2 fichiers lus (`auth.log`, `vide.log`) | CONFORME |
| Succès / échec ; date, compte, IP, type | `SshEvent` ; motifs M1–M4 | `parse_line` (46-60), regex (35-38) | `test_supported_formats` | 21 événements | CONFORME |
| Plusieurs formats ; lignes non reconnues **comptées** | syslog + ISO 8601 ; `unrecognized` | `SYSLOG_LINE`, `ISO_LINE` (28-32) ; `parse_files` (87-93) | `test_t13_malformed_lines_are_counted` | « Lignes non reconnues : 4 », listées | CONFORME |
| Échecs par IP et par compte ; top 3 des IP | `compute_failure_stats`, `top_failing_ips` | (114-124) | `test_t12_demo_log` | tableau top 3 et échecs par compte | CONFORME |
| R1 : N échecs par IP en M minutes (configurable) | fenêtre glissante inclusive | `detect_r1` (132-164) | `test_t16a_…`, `test_t17_…`, `test_t18a_…`, `test_t18b_…`, `test_t21_threshold_change` | R1 sur `203.0.113.10` ; `198.51.100.7` (5 échecs étalés sur 31 min) : pas d'alerte | CONFORME |
| R2 : succès après ≥ N échecs, même compte et IP, en M minutes | | `detect_r2` (167-190) | `test_t19_…`, `test_t20_…`, `test_t22d_…`, `test_t22e_…` | R2 `admin` ; `alice` (2 échecs) pas d'alerte avec N = 3 | CONFORME |
| Pas d'alertes dupliquées à la 2e analyse ; méthode documentée | identifiants stables (empreinte SHA-256) + fusion | `event_id` (104), `_alert_id` (247) ; `incidents.merge_alerts` (67) ; `docs/contracts.md` §8 | `test_t22_reanalysis_adds_nothing`, `test_repeated_analysis_creates_no_duplicate` | 2e `analyze` : « nouvelles alertes enregistrées : 0 » | CONFORME |
| Lignes malformées, ordre non chronologique, fichiers vides | tri par date ; ligne vide ignorée | `parse_files` (82-83, 100) | `test_t15_unordered_lines_give_the_same_alert`, `test_t14_empty_file` | `vide.log` lu sans erreur | CONFORME |

## F4 — Alertes et incidents (obligatoire)

| Exigence | Réalisation | Fichier / fonction | Test | Preuve | Statut |
|---|---|---|---|---|---|
| Alerte : identifiant, règle, date, IP, gravité, description | dataclass `Alert` | `models.py` (244-254) | `test_t16_r1_triggered_on_demo_log` | tableau des alertes | CONFORME |
| Convertir une alerte en incident | `create_incident_from_alert` | `incidents.py` (100-105) ; `commandes._convert` (231) | `test_t23_create_from_alert`, `test_t28_alert_cannot_be_converted_twice` | `incidents --convert 1` → INC-0001 | CONFORME |
| Lister, ouvrir, OPEN → IN_PROGRESS → RESOLVED | `ALLOWED_TRANSITIONS`, `change_status` | `models.py` (68-72) ; `incidents.py` (117-130) | `test_t24_…`, `test_only_forward_transitions_are_allowed` | `--status 1 IN_PROGRESS` ; `--show` | CONFORME |
| Refuser identifiants inexistants et transitions interdites | `IncidentNotFoundError`, `InvalidTransitionError` | `get_incident` (108-114), `change_status` (122-126) | `test_t25_…`, `test_t26_unknown_incident_creates_nothing` | `INC-0099` → code 1 ; IN_PROGRESS → OPEN refusé | CONFORME |
| Date de création et de dernière modification | `created_at`, `updated_at`, `history` | `models.Incident` (268-278) | `test_t24_valid_transitions_update_date_and_history` | `--show` : « Créé le … modifié le … » + historique | CONFORME |

## F5 — Sauvegarde et rapports (obligatoire)

| Exigence | Réalisation | Fichier / fonction | Test | Preuve | Statut |
|---|---|---|---|---|---|
| Sauvegarder / recharger les incidents en JSON ; ne rien perdre | écriture atomique ; fichier corrompu jamais écrasé | `write_json_atomic` (31-46), `_load_list` (175-192) | `test_t27_incidents_survive_a_restart`, `test_t27b_…`, `test_failed_write_keeps_old_file_and_leaves_no_temp_file` | relance : INC-0001 relu avec son historique | CONFORME |
| Rapport CSV de supervision + JSON alertes/incidents | | `rapports.py` (18-48) | `test_t29_supervision_csv`, `test_t30_json_report` | `report` : 3 fichiers | CONFORME |
| Résumé texte console : services indisponibles, IP suspectes, incidents ouverts, anomalies | `build_text_summary` | `rapports.py` (51-92) | `test_t30_text_summary` | résumé affiché (4 sur 7, 2 IP, 1 incident non résolu, 14 anomalies) | CONFORME |
| Lancement répété : pas de doublon d'incidents | 1 incident max par alerte | `create_incident_from_alert` (102-104) | `test_t28_…` | 2e conversion refusée | CONFORME |

## F6 — Interface et intégration (obligatoire)

| Exigence | Réalisation | Fichier / fonction | Test | Preuve | Statut |
|---|---|---|---|---|---|
| Menu console : charger, superviser, analyser, incidents, exporter | menu 1-5 + 0 ; mode commandes équivalent | `main.py` `FEATURES` (54-60), `run_menu` (139) | `MenuTest`, `test_menu_and_commands_share_the_same_catalogue` | `python main.py` | CONFORME |
| Messages compréhensibles, pas de plantage non maîtrisé | `SentinelError` + filet `except Exception` | `main.py` (157-164, 203-212) | `test_unexpected_error_in_command_mode_does_not_crash`, `test_invalid_choice_…` | « Erreur : incident inconnu : INC-0099 » | CONFORME (le filet attrape aussi ANO-AUDIT-002 : message, pas de trace) |
| Chemins configurables | `--config` ; chemins relatifs au fichier de configuration | `main.py` (96) ; `config._resolve_path` (236) | `test_relative_paths_resolved_from_config_directory`, `test_works_from_another_working_directory` | `--config donnees_inedites/config.json` | CONFORME |
| Code lisible, plusieurs modules, commenté | 11 modules `src/` ; règles vérifiées par test | `tests/test_architecture.py` | `test_modules_respect_allowed_dependencies`, `test_business_modules_never_print_nor_ask_input` | — | CONFORME |

## Autres exigences du CDC

| § | Exigence | Constat | Statut |
|---|---|---|---|
| §3 | Python 3.11+ ; Windows, Linux, macOS | `StrEnum` (3.11) ; CI Ubuntu + Windows, 3.11/3.12/3.13 ; macOS annoncé par le README mais **jamais exécuté** (ni en CI ni en local, cf. `docs/transparence-ia.md`) | CONFORME (macOS NON VÉRIFIÉ) |
| §3 | Bibliothèque standard privilégiée ; dépendance externe justifiée et déclarée | CLI : aucune dépendance ; web : `requirements.txt` (Flask, waitress), justifié dans `docs/deploiement-web.md` | CONFORME |
| §3 | Aucun accès réseau offensif, aucun scan | aucun code réseau dans `src/` | CONFORME |
| §3 | Données fictives, aucun secret | plages RFC 5737 / privées ; `test_demo_data_uses_documentation_ip_ranges_only` | CONFORME |
| §3 | Fonctionne sans Internet | analyse, incidents, rapports : 100 % locaux | CONFORME |
| §6 | Règles métier et cas limites (9 cas) | tous couverts : voir `docs/sentinel-crash-test.md` et tests T02-T28 | CONFORME |
| §7 | Architecture minimale, ≥ 5 tests | arborescence respectée ; 223 tests (v1.2.1) | CONFORME |
| §10 | Code, configuration d'exemple, données fictives | oui | CONFORME |
| §10 | README (installation, commandes, scénarios, limites) | `README.md` (« Limites connues », l. 166) | CONFORME |
| §10 | Documentation technique courte | `docs/documentation-technique.md` (99 lignes) | CONFORME |
| §10 | Plan de tests ≥ 10 cas dont 5 automatisés, résultats consignés | `docs/plan-de-tests.md` | CONFORME |
| §10 | Rapports exemples CSV, JSON, TXT | `docs/exemples/` | CONFORME |
| §10 | Journal d'équipe (répartition, jalons, difficultés, contributions, IA) | modèle et entrées IA présents ; **noms, contributions humaines, jalons, bilan vides** | **PARTIELLEMENT CONFORME** — à compléter par les étudiants |
| §10 | Soutenance : 6 diapositives max, démonstration, chaque membre parle | PPTX de 6 diapositives ; noms à compléter | CONFORME (noms à compléter) |
| §11 | Recette sur données inconnues sans adapter le code | `donnees_inedites/` rejoué ; `UnseenDataTest` | CONFORME |
| §12 | Annexe de transparence IA | `docs/transparence-ia.md` | CONFORME |
| §12 | Chaque étudiant explique une partie choisie par l'enseignant ; modification en direct | dépend des étudiants | **NON VÉRIFIÉ** (préparation : fiches 02-05, 10, 11) |
| §15 | Extensions facultatives | interface web locale réalisée ; R3, TCP réel, filtres de rapports : non réalisés | NON APPLICABLE (facultatif) |

## Ce qui est obligatoire / facultatif

- **Obligatoire et réalisé** : F1 à F6, en ligne de commande, hors ligne.
- **Facultatif et réalisé** : interface web locale (Flask) — elle **appelle le même moteur** et ne remplace rien.
- **Facultatif et non réalisé** : contrôles TCP réels, règle R3, filtres de rapports par période/gravité, rapport HTML statique.

## Points à défendre à l'oral

1. « La supervision est simulée, comme l'exige F2 ; le contrôle TCP réel est une extension facultative que
   nous n'avons pas faite. » (ne **jamais** dire qu'il existe).
2. « Le web est une extension : la démonstration principale se fait en ligne de commande. »
3. ANO-AUDIT-002 (ancienne réserve F1) se présente comme **anomalie trouvée en recette puis corrigée**, avec le
   test qui échouait avant et réussit après (exigence du support S3 §5).
