# Contrats d'interface

Ce document fixe **les fonctions publiques de chaque module** : nom, paramètres,
résultat et erreurs. Il permet aux quatre membres de travailler en parallèle.
Les décisions référencées `INT-xx` sont décrites dans [`decisions.md`](decisions.md).

**Règles :**

1. Les signatures ci-dessous sont vérifiées par les tests de contrat `test_public_functions_match_contract`
   (`tests/test_inventory.py`, etc.). Modifier une signature = modifier ce document **et** le test, dans la même PR, avec l'accord des membres concernés.
2. Les types de données sont ceux de `src/models.py`. Toutes les dates sont des `datetime` **avec fuseau**.
3. Une **erreur bloquante** lève une exception de `src/exceptions.py`. Une **donnée invalide isolée** produit une `Anomaly` (avec un `code` stable) et le traitement continue.
4. Aucun module de `src/` n'appelle `print()` ni `input()` (vérifié par test). L'affichage est le rôle de `main.py`, la mise en forme celui de `affichage.py`.

> **État réel (P0-FINAL)** : seuls `config.py`, `models.py`, `exceptions.py` et `affichage.py` sont implémentés.
> Les fonctions des autres modules lèvent `NotImplementedError`. Les mécanismes décrits en §8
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
Tous les chemins sont **absolus**, résolus depuis le dossier de la configuration (INT-02).

## 2. `inventory.py` — Membre A, Phase 1

| Fonction | Entrées | Sortie | Erreurs |
|---|---|---|---|
| `load_inventory(path, default_timeout_seconds)` | `.json` ou `.csv` ; délai pour les services sans délai | `InventoryResult` (machines valides + anomalies) | `InventoryError` : introuvable, illisible, JSON invalide, extension non gérée, racine incorrecte |
| `is_valid_ipv4(value)` | `str` | `bool` | — |
| `filter_by_environment(machines, environment)` | `list[Machine]`, `Environment` | `list[Machine]` (ordre conservé) | — |

Règles de validation (identiques en JSON et en CSV) :

| Situation | Effet | Code d'anomalie | Décision |
|---|---|---|---|
| Champ machine manquant ou vide (`id`, `name`, `ip`, `environment`, `services`) | machine rejetée | `MISSING_FIELD` | INT-07 |
| IPv4 invalide | machine rejetée | `INVALID_IP` | INT-07 |
| Environnement inconnu | machine rejetée | `INVALID_ENVIRONMENT` | INT-07 |
| Identifiant déjà vu sur une machine **valide** | occurrence rejetée | `DUPLICATE_ID` | INT-06 |
| Service : nom manquant, port non entier ou hors 1-65535, délai ≤ 0 | **service** rejeté | `INVALID_SERVICE` | INT-08 |
| Machine sans aucun service valide (liste vide comprise) | machine rejetée | `NO_VALID_SERVICE` | INT-08 |
| CSV : lignes d'un même `machine_id` avec nom/IP/environnement différents | machine rejetée | `INCONSISTENT_ROWS` | INT-07 |
| Inventaire vide | `InventoryResult` vide, **pas** d'exception | — | CDC §6 |

L'ordre de vérification est : champs de la machine → services → doublon d'identifiant. Ainsi une
première occurrence invalide ne « réserve » pas l'identifiant (INT-06).
Chaque anomalie conserve sa provenance : `source` (fichier), `location` (« machine #3 » en JSON,
« ligne 9 » en CSV), `reason` (texte), `code`.

## 3. `supervision.py` — Membre B, Phase 2

| Fonction | Entrées | Sortie | Erreurs |
|---|---|---|---|
| `load_scenarios(path)` | chemin JSON | `list[SupervisionResult]` | `ScenarioError` : introuvable, JSON invalide, racine incorrecte |
| `run_simulation(machines, scenarios)` | machines, résultats de scénario | `SupervisionReport` (résultats, bilan par machine, bilan global, anomalies) | — |

Règles : entrée de scénario invalide (statut inconnu, port non entier, date illisible) → ignorée + `INVALID_SCENARIO` ;
plusieurs résultats valides pour un même (machine, port) → le plus récent (INT-03) ;
même horodatage et statuts différents → le plus défavorable ERROR > DOWN > UP + `CONFLICTING_RESULTS` (INT-04) ;
service sans résultat → ERROR + `MISSING_SCENARIO` (INT-05) ; résultat hors inventaire → `UNKNOWN_TARGET`.
**Aucun accès réseau.**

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
Ligne non reconnue : anomalie `UNRECOGNIZED_LINE` ; ligne vide : ignorée sans anomalie.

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
Un identifiant inexistant ne crée **jamais** d'incident implicitement (CDC §6).

## 6. `rapports.py` — Membre D, Phase 3

| Fonction | Entrées | Sortie | Erreurs |
|---|---|---|---|
| `export_supervision_csv(report, path)` | `SupervisionReport` | chemin écrit | `ReportError` |
| `export_alerts_incidents_json(alerts, incidents, path)` | | chemin écrit | `ReportError` |
| `build_text_summary(supervision, log_result, alerts, incidents, anomalies)` | éléments éventuellement `None`/vides | `str` | — |
| `export_text_summary(summary, path)` | | chemin écrit | `ReportError` |

## 7. Présentation et interface

### 7.1 `affichage.py` — implémenté (INT-18)

| Fonction | Rôle |
|---|---|
| `color_supported(stream, environ=None) -> bool` | couleurs seulement sur un vrai terminal compatible ; jamais si `NO_COLOR` ou sortie redirigée |
| `style(text, color, enabled) -> str` | entoure d'un code ANSI si `enabled` |
| `banner(title, version, width=40, color=False) -> str` | bannière ASSR SENTINEL |
| `format_status(status, color=False) -> str` | UP vert, DOWN rouge, ERROR jaune ; le texte reste lisible sans couleur |
| `format_table(headers, rows, empty_message="(aucune donnée)") -> str` | tableau aligné ; `ValueError` si une ligne n'a pas le bon nombre de colonnes |

### 7.2 `main.py` (INT-11, INT-12)

```text
python main.py [--config CHEMIN] [--no-color]                 menu interactif
python main.py [--config CHEMIN] inventory [--environment production|test]
python main.py [--config CHEMIN] supervision | analyze | incidents | report
python main.py --help | --version
```

| Code | Signification |
|---|---|
| 0 | exécution réussie |
| 1 | erreur métier bloquante ou erreur de fichier |
| 2 | arguments invalides (argparse) |
| 3 | fonctionnalité non implémentée — aucun traitement effectué |
| 130 | interruption clavier |

- Le menu et les commandes partagent le même catalogue `FEATURES` et la même fonction `run_feature`.
- Chaque phase **enregistre** son traitement dans `HANDLERS[<commande>]` : signature
  `handler(config: AppConfig, options: RunOptions, out: TextIO) -> int`. Tant qu'aucun traitement
  n'est enregistré, la commande répond « NON IMPLÉMENTÉ » et renvoie 3.
- Dans le menu, une `SentinelError` est affichée et le menu continue ; en mode commande, elle produit le code 1.

## 8. Stratégies techniques prévues (non encore implémentées)

### 8.1 Normalisation des horodatages
- Tous les horodatages sont convertis en `datetime` avec fuseau.
- Syslog (`Nov 30 08:00:05`) : sans année ni fuseau → `logs.default_year` et `logs.default_timezone`.
- ISO 8601 (`2026-11-30T09:00:00+00:00`) : fuseau de la ligne ; s'il est absent → `default_timezone`.
- Date impossible (`Nov 31 99:99:99`) → ligne non reconnue (anomalie), jamais d'exception.
- *Limite :* un journal syslog à cheval sur le 31 décembre recevrait la même année pour toutes les lignes.

### 8.2 Journaux non triés
Les événements sont **triés par horodatage** (puis par fichier et numéro de ligne, pour un ordre déterministe) avant toute détection. L'ordre du fichier n'est jamais utilisé.

### 8.3 Fenêtres temporelles glissantes (INT-01)
- Fenêtre **inclusive** : t_dernier − t_premier ≤ M minutes.
- R1 : pour chaque IP, fenêtre glissante sur les échecs triés (deux indices) ; alerte dès qu'une fenêtre contient ≥ N échecs. Après une alerte, la recherche reprend après le dernier échec de cette fenêtre : **une rafale = une alerte**.
- R2 : pour chaque succès (compte, IP) à l'instant t, compter les échecs du même (compte, IP) avec t − M ≤ horodatage ≤ t. Alerte si ≥ N. Un échec horodaté à la **même seconde** que le succès est compté (ordre réel inconnu).
- Cas limites testés : seuil exact (N), seuil − 1 (N − 1), fenêtre exacte (M), dépassement (M + 1 s), lignes désordonnées.

### 8.4 Identifiants d'événements et déduplication (INT-14)

**Méthode.** `event_id` = SHA-256 de « ligne normalisée + `#` + rang d'occurrence ».
- *Ligne normalisée* : ligne d'origine sans `\r`, `\n` ni espaces de fin.
- *Rang d'occurrence* : 0 pour la première apparition de cette ligne identique **dans son fichier**, 1 pour la deuxième, etc.
- Le nom du fichier n'entre **pas** dans l'empreinte.

Conséquence : chaque fichier est vu comme un **multiensemble** de lignes ; l'union de plusieurs fichiers garde, pour chaque ligne identique, le **nombre maximal** d'occurrences trouvé dans un fichier.

| Situation | Résultat | Correct ? |
|---|---|---|
| Même fichier analysé deux fois (ou listé deux fois) | mêmes `event_id` → doublons ignorés | ✅ |
| Fichier renommé | nom absent de l'empreinte → mêmes `event_id` | ✅ |
| Fichier complété (lignes ajoutées à la fin) | lignes anciennes inchangées, nouvelles lignes ajoutées | ✅ |
| Deux lignes identiques légitimes dans un fichier (deux échecs à la même seconde) | rangs 0 et 1 → deux événements | ✅ |
| Deux fichiers se recouvrant (rotation `auth.log` / `auth.log.1`) | lignes communes fusionnées | ✅ |
| Lignes ajoutées **au début** d'un fichier | rangs décalés mais même nombre d'occurrences → même multiensemble | ✅ |
| Deux machines écrivant des lignes strictement identiques (même seconde, hôte, PID, port) dans deux fichiers différents | **fusionnées à tort** | ⚠️ limite : très improbable car la ligne contient hôte, PID et port source |
| Même événement écrit dans deux formats différents (syslog et ISO) | **non reconnu comme doublon** | ⚠️ limite : aucune clé commune fiable |
| Ligne identique apparaissant 1 fois dans A et 1 fois dans B, mais correspondant à 2 événements réels | comptée une fois | ⚠️ limite acceptée (indiscernable sans identifiant dans le journal) |

**La déduplication n'est pas parfaite** : les journaux SSH ne contiennent pas d'identifiant unique. La méthode garantit qu'une **réanalyse** ne crée pas de doublon et qu'une **répétition légitime** n'est pas supprimée ; les limites ci-dessus sont assumées et seront présentées en soutenance.
Les événements ne sont pas persistés : la déduplication d'une exécution à l'autre repose sur les identifiants d'alertes (§8.5).

### 8.5 Identifiants stables des alertes (INT-15, INT-16)
- `alert_id` = `R1-` ou `R2-` + 16 premiers caractères hexadécimaux du SHA-256 de « règle | IP | compte (R2) | `event_id` du premier événement de la fenêtre déclenchante ».
- Mêmes événements → même `alert_id` → `merge_alerts` n'ajoute rien lors d'une seconde analyse.
- **Ajout d'événements antérieurs** : la fenêtre déclenchante peut commencer plus tôt et produire un autre `alert_id` pour la même attaque. Règle complémentaire : une nouvelle alerte de **même règle et même IP** (et même compte pour R2) qui **partage au moins un `event_id`** avec une alerte existante est considérée comme déjà connue (non ajoutée).
- **Changement de seuil** : le seuil n'entre pas dans `alert_id`. Une alerte déjà enregistrée n'est jamais supprimée ; les nouvelles alertes sont fusionnées avec la règle précédente. Pour démontrer l'effet d'un seuil, l'analyse affiche séparément « alertes détectées dans cette analyse » et « nouvelles alertes enregistrées ».

### 8.6 Incidents
- Au plus **un incident par `alert_id`** (`DuplicateIncidentError`).
- Numérotation `INC-0001`, `INC-0002`… (numéro maximal existant + 1), jamais réutilisée.
- Transitions : uniquement celles de `models.ALLOWED_TRANSITIONS` (OPEN → IN_PROGRESS → RESOLVED) ; sinon `InvalidTransitionError`, l'incident n'est pas modifié.
- Chaque transition ajoute un `StatusChange` à `history` et met à jour `updated_at` ; `created_at` ne change jamais.

### 8.7 Persistance JSON (INT-17)
- Écriture dans un fichier temporaire du **même dossier** (`tempfile.NamedTemporaryFile(dir=..., delete=False)`), écriture complète, `flush` + `os.fsync`, puis `os.replace` (remplacement atomique sous Windows et POSIX).
- En cas d'erreur pendant l'écriture : le fichier temporaire est supprimé, l'ancien fichier reste intact.
- Fichier existant mais illisible ou corrompu : `PersistenceError`, **aucune sauvegarde** par-dessus (l'utilisateur doit corriger ou déplacer le fichier).
- Format : objet racine `{"version": 1, "incidents": [...]}` (idem `alerts`) pour permettre une évolution.
- **Limite : une seule instance écrivante.** Aucun verrou de fichier : deux instances lancées en même temps pourraient perdre des modifications (la dernière écriture l'emporte). Sous Windows, `os.replace` peut échouer si un autre programme a ouvert le fichier (antivirus, éditeur) : l'erreur est signalée (`PersistenceError`) et l'ancien fichier conservé.

### 8.8 Codes d'anomalie (champ `Anomaly.code`)

`MISSING_FIELD`, `INVALID_IP`, `INVALID_ENVIRONMENT`, `DUPLICATE_ID`, `INVALID_SERVICE`, `NO_VALID_SERVICE`,
`INCONSISTENT_ROWS` (inventaire) · `INVALID_SCENARIO`, `CONFLICTING_RESULTS`, `MISSING_SCENARIO`, `UNKNOWN_TARGET`
(supervision) · `UNRECOGNIZED_LINE` (journaux). Toute nouvelle valeur est ajoutée ici.
