# Contrats d'interface

Ce document fixe **les fonctions publiques de chaque module** : nom, paramètres,
résultat et erreurs. Il permet aux quatre membres de travailler en parallèle.

**Règles :**

1. Les signatures ci-dessous sont vérifiées par les tests `test_public_functions_match_contract`
   (`tests/test_inventory.py`, etc.). Modifier une signature = modifier ce document **et** le test, dans la même PR, avec l'accord des membres concernés.
2. Les types de données sont ceux de `src/models.py`. Toutes les dates sont des `datetime` **avec fuseau**.
3. Une **erreur bloquante** lève une exception de `src/exceptions.py`. Une **donnée invalide isolée** produit une `Anomaly` et le traitement continue.
4. Aucun module métier n'affiche (`print`) quoi que ce soit : l'affichage est le rôle de `main.py`.

> **État réel (Phase 0)** : seuls `config.py`, `models.py` et `exceptions.py` sont implémentés.
> Les autres fonctions lèvent `NotImplementedError`. Les mécanismes décrits en §8
> (déduplication, identifiants stables, écriture atomique…) sont des **stratégies prévues**,
> pas des fonctionnalités opérationnelles.

---

## 1. `config.py` — implémenté

| Fonction | Entrées | Sortie | Erreurs |
|---|---|---|---|
| `load_config(path)` | `str \| Path` | `AppConfig` | `ConfigError` : fichier introuvable, illisible, JSON invalide (ligne/colonne indiquées), clé manquante, type ou valeur hors limites |
| `parse_config(data, base_dir, config_path=None)` | `dict` déjà décodé, dossier de référence | `AppConfig` | `ConfigError` |
| `parse_timezone(value, key="fuseau")` | `"UTC"`, `"Z"`, `"+HH:MM"`, `"-HH:MM"` | `tzinfo` | `ConfigError` |

`AppConfig` (immuable) : `config_path`, `base_dir`, `inventory_path`, `supervision_mode`,
`scenario_path`, `default_timeout_seconds`, `log_paths` (tuple), `default_timezone`,
`default_year` (`int | None`), `r1`, `r2` (`RuleConfig`), `incidents_path`, `alerts_path`, `reports_dir`.
Tous les chemins sont **absolus** (déjà résolus).

## 2. `inventory.py` — Membre A, Phase 1

| Fonction | Entrées | Sortie | Erreurs |
|---|---|---|---|
| `load_inventory(path, default_timeout_seconds)` | `.json` ou `.csv` ; délai pour les services sans délai | `InventoryResult` (machines valides + anomalies) | `InventoryError` : introuvable, illisible, JSON invalide, extension non gérée, racine incorrecte |
| `is_valid_ipv4(value)` | `str` | `bool` | — |
| `filter_by_environment(machines, environment)` | `list[Machine]`, `Environment` | `list[Machine]` (ordre conservé) | — |

Comportements attendus : identifiant dupliqué → la **première** occurrence est gardée, les suivantes rejetées ;
IPv4 invalide, port hors 1–65535, champ manquant, environnement inconnu → machine rejetée + anomalie ;
inventaire vide → `InventoryResult` vide, pas d'exception.
*À décider en Phase 1 :* un seul service invalide rejette-t-il toute la machine ou seulement ce service ?

## 3. `supervision.py` — Membre B, Phase 2

| Fonction | Entrées | Sortie | Erreurs |
|---|---|---|---|
| `load_scenarios(path)` | chemin JSON | `list[SupervisionResult]` | `ScenarioError` : introuvable, JSON invalide, racine incorrecte |
| `run_simulation(machines, scenarios)` | machines, résultats de scénario | `SupervisionReport` (résultats, bilan par machine, bilan global, anomalies) | — |

Règles proposées (à valider) : entrée de scénario invalide (statut inconnu, port non entier…) → anomalie et ignorée ;
plusieurs résultats valides pour un même (machine, port) → **le plus récent** est retenu ;
service sans résultat → `ERROR` + anomalie ; résultat pour une machine/un port hors inventaire → anomalie.

## 4. `logs.py` — Membre C, Phases 2-3

| Fonction | Entrées | Sortie | Erreurs |
|---|---|---|---|
| `parse_line(line, source_file, line_number, occurrence, default_year, default_tz)` | une ligne brute | `SshEvent` ou `None` (ligne non reconnue) | — |
| `parse_files(paths, default_year, default_tz)` | liste de chemins | `LogParseResult` | `LogFileError` : fichier introuvable ou illisible |
| `compute_failure_stats(events)` | événements | `FailureStats` (échecs par IP, par compte) | — |
| `top_failing_ips(events, limit=3)` | événements | `list[(ip, nb)]`, décroissant, égalité triée par IP | — |
| `detect_r1(events, rule)` | événements, `RuleConfig` | `list[Alert]` (vide si `rule.enabled` est faux) | — |
| `detect_r2(events, rule)` | événements, `RuleConfig` | `list[Alert]` | — |

`default_year` : si la configuration ne le fournit pas (`None`), `main.py` passe l'année courante.

## 5. `incidents.py` — Membre D, Phase 3

| Fonction | Entrées | Sortie | Erreurs |
|---|---|---|---|
| `write_json_atomic(data, path)` | objet sérialisable, chemin | — | `PersistenceError` |
| `load_incidents(path)` / `load_alerts(path)` | chemin | liste (vide si le fichier n'existe pas) | `PersistenceError` si JSON invalide — **le fichier n'est pas écrasé** |
| `save_incidents(incidents, path)` / `save_alerts(alerts, path)` | liste, chemin | — | `PersistenceError` |
| `merge_alerts(existing, new)` | deux listes | `(liste fusionnée, nb ajoutées)` | — |
| `create_incident(incidents, description, severity, now, alert_id=None)` | | `Incident` OPEN ajouté à la liste | — |
| `create_incident_from_alert(incidents, alert, now)` | | `Incident` | `DuplicateIncidentError` |
| `get_incident(incidents, incident_id)` | | `Incident` | `IncidentNotFoundError` |
| `change_status(incidents, incident_id, new_status, now, comment="")` | | `Incident` modifié | `IncidentNotFoundError`, `InvalidTransitionError` |

`now` est un paramètre (et non `datetime.now()` à l'intérieur) pour rendre les tests déterministes.

## 6. `rapports.py` — Membre D, Phase 3

| Fonction | Entrées | Sortie | Erreurs |
|---|---|---|---|
| `export_supervision_csv(report, path)` | `SupervisionReport` | chemin écrit | `ReportError` |
| `export_alerts_incidents_json(alerts, incidents, path)` | | chemin écrit | `ReportError` |
| `build_text_summary(supervision, log_result, alerts, incidents, anomalies)` | éléments éventuellement `None`/vides | `str` | — |
| `export_text_summary(summary, path)` | | chemin écrit | `ReportError` |

## 7. `main.py` — Membre A

- `main(argv=None, input_func=input) -> int` : code de sortie (0 OK, 1 configuration, 2 arguments, 130 Ctrl+C).
- `run_menu(config, input_func=input) -> int`.
- Toute `SentinelError` levée par une action du menu est affichée et le menu continue.

## 8. Stratégies techniques prévues (non encore implémentées)

### 8.1 Normalisation des horodatages
- Tous les horodatages sont convertis en `datetime` avec fuseau.
- Syslog (`Nov 30 08:00:05`) : sans année ni fuseau → `logs.default_year` et `logs.default_timezone`.
- ISO 8601 (`2026-11-30T09:00:00+00:00`) : fuseau de la ligne ; s'il est absent → `default_timezone`.
- Date impossible (`Nov 31 99:99:99`) → ligne non reconnue (anomalie), jamais d'exception.
- *Limite connue :* un journal syslog à cheval sur le 31 décembre recevrait la même année pour toutes les lignes.

### 8.2 Journaux non triés
Les événements sont **triés par horodatage** (puis par fichier et numéro de ligne, pour un ordre déterministe) avant toute détection. L'ordre du fichier n'est jamais utilisé.

### 8.3 Fenêtres temporelles glissantes
- Fenêtre **inclusive** : des événements à t₀ et t₀ + M minutes exactement sont dans la même fenêtre (décision à valider, testée par T18).
- R1 : pour chaque IP, fenêtre glissante sur les échecs triés (deux indices) ; alerte dès qu'une fenêtre contient ≥ N échecs. Après une alerte, la recherche reprend après le dernier échec de cette fenêtre (une rafale = une alerte).
- R2 : pour chaque succès (compte, IP) à l'instant t, compter les échecs du même (compte, IP) dans [t − M, t]. Alerte si ≥ N.

### 8.4 Déduplication des événements sans perte d'occurrences légitimes
- `event_id` = SHA-256 de « ligne normalisée (espaces de fin retirés) + `#` + rang d'occurrence de cette ligne identique dans son fichier ».
- Deux lignes identiques dans un même fichier (deux échecs à la même seconde) ont des rangs différents → **deux événements conservés**.
- Le même fichier analysé deux fois (ou deux fichiers se recouvrant) → mêmes `event_id` → doublons ignorés et comptés dans `duplicates_ignored`.

### 8.5 Identifiants stables des alertes
`alert_id` = règle + préfixe du SHA-256 de « règle | IP | compte | `event_id` du premier événement de la fenêtre déclenchante ». Les mêmes données produisent toujours le même identifiant ; une seconde analyse ne crée donc pas de nouvelle alerte (`merge_alerts`).

### 8.6 Absence de duplication des incidents
Au plus **un incident par `alert_id`** : `create_incident_from_alert` refuse une alerte déjà convertie. Les incidents sont numérotés `INC-0001`, `INC-0002`… (numéro maximal existant + 1), jamais réutilisés.

### 8.7 Persistance JSON, écriture atomique et préservation des données
- Écriture dans un fichier temporaire du **même dossier**, `flush` + `os.fsync`, puis `os.replace` (remplacement atomique sous Windows et POSIX).
- En cas d'erreur pendant l'écriture : le fichier temporaire est supprimé, l'ancien fichier reste intact.
- Fichier de persistance existant mais illisible/corrompu : `PersistenceError`, **aucune sauvegarde** n'est faite par-dessus (l'utilisateur doit corriger ou déplacer le fichier).
- Format : objet racine `{"version": 1, "incidents": [...]}` pour permettre une évolution future.
