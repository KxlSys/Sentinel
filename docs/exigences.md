# Matrice des exigences

Sources : **CDC** = cahier des charges · **S3** = support pédagogique Séance 3.
État au 06/12/2026 (v1.2.1) : ✅ fait et testé · ⏳ à faire par l'équipe.

## Fonctionnalités obligatoires (CDC §4)

| Exigence | Module | Preuve | État |
|---|---|---|---|
| F1 Inventaire JSON et CSV, champs obligatoires | `inventory.py` | `test_inventory.py` | ✅ |
| F1 Doublons, IP invalides, ports hors 1-65535, champs manquants détectés | `inventory.py` | T03-T06 | ✅ |
| F1 Invalides ignorés sans interruption + récapitulatif | `inventory.py`, `commandes.py` | T06, `python main.py inventory` | ✅ |
| F1 Lister / filtrer par environnement | `inventory.py` | `inventory --environment test` | ✅ |
| F1 Configuration JSON (seuils, chemins, options) | `config.py` | `test_config.py` | ✅ |
| F2 Statuts UP / DOWN / ERROR lus dans un scénario JSON remplaçable | `supervision.py` | T09-T11 | ✅ |
| F2 Simulation sans réseau ; bilan par machine et global | `supervision.py` | `test_summaries` | ✅ |
| F3 Un ou plusieurs fichiers, plusieurs formats | `logs.py` | `test_supported_formats` | ✅ |
| F3 Lignes non reconnues comptabilisées | `logs.py` | T13 | ✅ |
| F3 Échecs par IP et par compte, top 3 des IP | `logs.py` | `test_t12_demo_log`, `analyze` | ✅ |
| F3 Règles R1 et R2 configurables | `logs.py` | T16-T21 | ✅ |
| F3 Pas d'alertes dupliquées, méthode documentée | `logs.py`, `incidents.py` | T22, `documentation-technique.md` §5 | ✅ |
| F3 Lignes malformées, désordre, fichiers vides | `logs.py` | T13-T15 | ✅ |
| F4 Alertes (id, règle, date, IP, gravité, description) → incident | `incidents.py` | T23 | ✅ |
| F4 Lister, ouvrir, OPEN → IN_PROGRESS → RESOLVED | `incidents.py`, `commandes.py` | T24, menu 4 | ✅ |
| F4 Identifiants inexistants et transitions interdites refusés | `incidents.py` | T25, T26 | ✅ |
| F4 Dates de création et de dernière modification | `incidents.py` | T24 | ✅ |
| F5 Sauvegarde / rechargement JSON sans perte | `incidents.py` | T27, `test_t27b_…` | ✅ |
| F5 Rapport CSV de supervision, rapport JSON alertes et incidents | `rapports.py` | T29, T30 | ✅ |
| F5 Résumé texte console (services KO, IP suspectes, incidents ouverts, anomalies) | `rapports.py` | T30, `report` | ✅ |
| F5 Pas de doublon d'incidents en relançant | `incidents.py` | T28 | ✅ |
| F6 Menu : charger, superviser, analyser, incidents, rapports | `main.py` | `test_cli.py` | ✅ |
| F6 Messages clairs, pas de plantage | `main.py`, `commandes.py` | Crash Test cas 10 | ✅ |
| F6 Chemins configurables | `config.py` | `--config`, `test_relative_paths…` | ✅ |
| F6 Code modulaire et lisible | tous | `test_architecture.py` | ✅ |

## Cas limites (CDC §6)

| Cas | Comportement | État |
|---|---|---|
| Inventaire vide | message, bilan à zéro, pas de division par zéro | ✅ |
| Fichier introuvable / JSON invalide | erreur compréhensible, code de sortie 1 | ✅ |
| IP invalide / port 70000 | ligne rejetée, anomalie enregistrée | ✅ |
| Lignes SSH mélangées | détection sur les horodatages | ✅ |
| Événement répété | déduplication documentée, occurrences légitimes conservées | ✅ |
| 5 échecs en 10 minutes | alerte (seuil configurable) | ✅ |
| Service inaccessible | DOWN / ERROR, autres services traités | ✅ |
| Deux exécutions successives | persistance, pas de doublon | ✅ |
| Incident inconnu | erreur claire, aucun incident créé | ✅ |

## Livrables (CDC §10) et exigences S3

| Livrable | Emplacement | État |
|---|---|---|
| Code, configuration, données fictives | racine, `data/` | ✅ |
| README | `README.md` | ✅ |
| Documentation technique (2-3 pages) | `docs/documentation-technique.md` | ✅ |
| Plan de tests ≥ 10 cas, ≥ 5 automatisés | `docs/plan-de-tests.md` | ✅ |
| Rapports exemples CSV / JSON / TXT générés | `docs/exemples/` | ✅ |
| Journal d'équipe, usage de l'IA | `docs/journal-equipe.md`, `docs/transparence-ia.md` | ⏳ à compléter par l'équipe |
| Soutenance ≤ 6 diapositives | `docs/soutenance.md`, `docs/soutenance/ASSR-Sentinel-Soutenance.pptx` (6 diapositives) | ✅ support prêt (noms à compléter par l'équipe) |
| S3 Sentinel Crash Test | `docs/sentinel-crash-test.md` | ✅ (10/10 OK) |
| S3 Anomalie corrigée et retestée | `docs/journal-anomalies.md` | ✅ |
| S3 / CDC §11 Démonstration sur données inédites | `donnees_inedites/`, T31 | ✅ |
