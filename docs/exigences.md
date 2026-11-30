# Matrice de traçabilité des exigences

Source : *Cahier des charges ASSR Sentinel, version 1.0* (§3 à §12).
États possibles : **À faire** · **Préparé** (contrat, données ou structure prêts, pas de code métier) · **En cours** · **Fait** (implémenté ET testé).

Dernière mise à jour : 2026-11-30 (Phase 0 — FOUNDATION).

## Contraintes générales (§3)

| Exigence | Module | Critère de recette | Tests | État |
|---|---|---|---|---|
| C1 Python ≥ 3.11, Windows/Linux/macOS | tous | CI verte sur Ubuntu et Windows, Python 3.11 et 3.12 | CI | Préparé (CI écrite, non exécutée : pas de dépôt distant) |
| C2 Interface CLI obligatoire | `main.py` | `python main.py` affiche le menu | `test_cli` | Fait (menu ; fonctions 1-5 non implémentées) |
| C3 Bibliothèque standard privilégiée | tous | aucune dépendance dans `pyproject.toml` | revue | Fait |
| C4 Aucun accès réseau offensif, aucun scan, aucune authentification | `supervision.py` | mode simulation uniquement | `test_config` (mode inconnu refusé) | Fait pour la configuration |
| C5 Données fictives, aucun secret | `data/` | IP des plages RFC 5737 | `test_demo_data_uses_documentation_ip_ranges_only` | Fait |
| C6 Fonctionnement sans Internet | tous | aucune bibliothèque réseau utilisée | revue | Fait (Phase 0) |

## F1 — Inventaire et configuration

| Exigence | Module | Critère de recette | Tests | État |
|---|---|---|---|---|
| F1.1 Charger l'inventaire JSON | `inventory.py` | machines valides chargées | T01 | Préparé |
| F1.2 Charger l'inventaire CSV | `inventory.py` | idem en CSV | T01 | Préparé |
| F1.3 Champs machine : id unique, nom, IPv4, environnement, services (nom, port, délai) | `models.py` | dataclasses `Machine`, `Service` | `test_models` | Fait (structures) |
| F1.4 Configuration JSON : seuils, chemins, options | `config.py` | `config.json` validé, erreurs nommant la clé | `test_config` (20 tests) | **Fait** |
| F1.5 Détecter identifiants dupliqués | `inventory.py` | anomalie, 2e occurrence rejetée | T03 | Préparé (données) |
| F1.6 Détecter IPv4 invalides | `inventory.py` | anomalie | T04 | Préparé (données) |
| F1.7 Détecter ports hors 1-65535 | `inventory.py` | anomalie (port 0, 70000) | T05 | Préparé (données) |
| F1.8 Détecter champs manquants | `inventory.py` | anomalie | T06 | Préparé (données) |
| F1.9 Ignorer les invalides sans interrompre + récapitulatif | `inventory.py`, `main.py` | machines valides traitées, liste d'anomalies affichée | T03-T06 | Préparé |
| F1.10 Lister/filtrer par environnement | `inventory.py`, `main.py` | filtre production / test | T01 | Préparé |
| §6 Inventaire vide | `inventory.py`, `models.py` | message, bilan à zéro, pas de division par zéro | T02, `test_availability_rate_without_services…` | Préparé (calcul sûr fait) |
| §6 Fichier introuvable / JSON invalide | `config.py`, `inventory.py`, `main.py` | erreur claire, code de sortie non nul | T07, T08, `test_cli` | Fait pour la configuration ; Préparé pour l'inventaire |

## F2 — Supervision simulée

| Exigence | Module | Critère de recette | Tests | État |
|---|---|---|---|---|
| F2.1 Lire UP/DOWN/ERROR depuis scénarios JSON (date, machine, port) | `supervision.py` | résultats associés aux services | T09-T11 | Préparé (données) |
| F2.2 Mode simulation sans réseau, scénario remplaçable | `supervision.py`, `config.py` | chemin configurable, aucun socket | T31 | Préparé |
| F2.3 Bilan par machine et global | `supervision.py`, `models.py` | compteurs UP/DOWN/ERROR | T09-T11 | Préparé (`StatusCounts` fait) |
| §6 Service inaccessible : DOWN/ERROR, autres services traités | `supervision.py` | les autres résultats sont présents | T10, T11 | Préparé |
| F2.4 Contrôles TCP réels | — | facultatif, cibles autorisées | — | Hors périmètre (extension) |

## F3 — Analyse des journaux SSH

| Exigence | Module | Critère de recette | Tests | État |
|---|---|---|---|---|
| F3.1 Lire un ou plusieurs fichiers | `logs.py` | `logs.paths` est une liste | T12 | Préparé |
| F3.2 Extraire date, compte, IP, type | `logs.py` | `SshEvent` | T12 | Préparé |
| F3.3 Plusieurs formats de lignes | `logs.py` | syslog + ISO 8601 | T12 | Préparé (données) |
| F3.4 Lignes non reconnues comptabilisées | `logs.py` | compteur + anomalies | T13 | Préparé (données) |
| F3.5 Échecs par IP et par compte, top 3 IP | `logs.py` | `FailureStats`, `top_failing_ips` | T12 | Préparé |
| F3.6 R1 configurable | `logs.py`, `config.py` | N, M lus dans la config | T16, T17, T18, T21 | Préparé (config faite) |
| F3.7 R2 configurable | `logs.py`, `config.py` | idem | T19, T20, T21 | Préparé (config faite) |
| F3.8 Pas d'alertes dupliquées à la 2e analyse, méthode documentée | `logs.py`, `incidents.py` | `alert_id` stable | T22 | Préparé (méthode documentée, contracts §8) |
| F3.9 Lignes malformées, ordre non garanti, fichiers vides | `logs.py` | pas d'arrêt brutal | T13, T14, T15 | Préparé (données) |

## F4 — Alertes et incidents

| Exigence | Module | Critère de recette | Tests | État |
|---|---|---|---|---|
| F4.1 Alerte : id, règle, date, IP, gravité, description | `models.py` | dataclass `Alert` | `test_models` | Fait (structure) |
| F4.2 Convertir une alerte en incident | `incidents.py` | `create_incident_from_alert` | T23 | Préparé |
| F4.3 Lister, ouvrir un incident | `incidents.py`, `main.py` | menu 4 | T23 | Préparé |
| F4.4 OPEN → IN_PROGRESS → RESOLVED | `models.py`, `incidents.py` | table `ALLOWED_TRANSITIONS` | T24, `test_only_forward_transitions_are_allowed` | Préparé (table faite) |
| F4.5 Refuser identifiants inexistants | `incidents.py` | `IncidentNotFoundError`, aucun incident créé | T26 | Préparé |
| F4.6 Refuser transitions interdites | `incidents.py` | `InvalidTransitionError` | T25 | Préparé |
| F4.7 Dates de création et de dernière modification | `models.py` | `created_at`, `updated_at`, `history` | T24 | Préparé (structure) |

## F5 — Sauvegarde et rapports

| Exigence | Module | Critère de recette | Tests | État |
|---|---|---|---|---|
| F5.1 Sauvegarder/recharger les incidents en JSON | `incidents.py` | relance → incidents et historique retrouvés | T27 | Préparé |
| F5.2 Données existantes non perdues | `incidents.py` | écriture atomique, fichier corrompu non écrasé | T27 | Préparé (méthode documentée) |
| F5.3 Export CSV supervision | `rapports.py` | fichier CSV | T29 | Préparé |
| F5.4 Export JSON alertes et incidents | `rapports.py` | fichier JSON | T30 | Préparé |
| F5.5 Résumé texte console (services KO, IP suspectes, incidents ouverts, anomalies) | `rapports.py`, `main.py` | résumé affiché + TXT | T30 | Préparé |
| F5.6 Pas de doublons d'incidents en relançant | `incidents.py` | 1 incident max par alerte | T28 | Préparé |

## F6 — Interface et intégration

| Exigence | Module | Critère de recette | Tests | État |
|---|---|---|---|---|
| F6.1 Menu : charger, superviser, analyser, incidents, exporter | `main.py` | 5 options + quitter | `test_menu_displays_and_quits` | Fait (structure ; actions non implémentées) |
| F6.2 Messages compréhensibles, pas de plantage non maîtrisé | `main.py` | choix invalide, EOF, Ctrl+C, config absente/invalide | `test_cli` (7 tests) | Fait (Phase 0) |
| F6.3 Chemins configurables | `config.py`, `main.py` | `--config`, chemins dans le JSON | `test_relative_paths…` | Fait |
| F6.4 Code lisible, modulaire, commenté | tous | dépendances contrôlées | `test_architecture` | Fait (Phase 0) |

## Livrables (§10) et recette (§11)

| Livrable / démonstration | Emplacement | État |
|---|---|---|
| Code exécutable, configuration d'exemple, données fictives | racine, `data/` | Préparé |
| README (installation, prérequis, commandes, scénarios, limites) | `README.md` | Préparé (à compléter à chaque phase) |
| Documentation technique 2-3 pages | `docs/architecture.md`, `docs/formats-donnees.md`, `docs/contracts.md` | Préparé (à condenser en 2-3 pages pour la remise) |
| Plan de tests ≥ 10 cas dont 5 automatisés, résultats consignés | `docs/plan-de-tests.md` | Préparé |
| Rapports exemples CSV, JSON, TXT générés | `docs/exemples/` (à créer) | À faire |
| Journal d'équipe + IA | `docs/journal-equipe.md`, `docs/transparence-ia.md` | Préparé |
| Soutenance ≤ 6 diapositives | — | À faire |
| §11 Données inédites sans modifier le code | T31 | À faire |
