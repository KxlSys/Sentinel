# 05 — Membre D : alertes, incidents, persistance et rapports

CDC §8 : « Membre D — Incidents et rapports : workflow, persistance, exports. »
CDC §11 : « Redémarrer le logiciel et retrouver les incidents et leur historique. »

## 1. Objectifs

D sait :
1. expliquer le cycle OPEN → IN_PROGRESS → RESOLVED et pourquoi les autres transitions sont refusées ;
2. expliquer comment une alerte devient **au plus un** incident ;
3. expliquer la sauvegarde JSON **atomique** et pourquoi un fichier corrompu n'est jamais écrasé ;
4. montrer la conversion objet ↔ JSON (dates comprises) ;
5. décrire les 3 rapports (CSV, JSON, TXT) et le résumé console.

## 2. Fichiers

| Fichier | Rôle |
|---|---|
| `src/incidents.py` | persistance, fusion des alertes, incidents, transitions, conversions JSON |
| `src/rapports.py` | exports CSV / JSON / TXT, résumé texte |
| `src/models.py` | `IncidentStatus` (l. 58), `ALLOWED_TRANSITIONS` (l. 68), `Alert` (l. 244), `StatusChange` (l. 258), `Incident` (l. 268) |
| `src/commandes.py` | `run_incidents` (l. 172), sous-menu (l. 188), `_convert` (l. 231), `_change` (l. 239), `run_report` (l. 294) |
| `out/alerts.json`, `out/incidents.json`, `out/*.csv/json/txt` | fichiers produits (non versionnés) |
| `docs/exemples/` | rapports exemples versionnés (livrable CDC §10) |
| `tests/test_incidents.py` (17), `tests/test_rapports.py` (6) | tests |

## 3. Fonctions principales

| Fonction | Ligne | Rôle | Erreur |
|---|---|---|---|
| `write_json_atomic(data, path)` | 31 | écriture sûre via fichier temporaire + `os.replace` | `PersistenceError` |
| `load_incidents(path)` / `save_incidents(incidents, path)` | 49 / 54 | relire / sauvegarder | `PersistenceError` si corrompu |
| `load_alerts` / `save_alerts` | 58 / 63 | idem pour les alertes | idem |
| `merge_alerts(existing, new)` | 67 | ajout sans doublon → `(liste, nb ajoutées)` | — |
| `create_incident(incidents, description, severity, now, alert_id)` | 86 | numérotation `INC-0001`, `INC-0002`… | — |
| `create_incident_from_alert(incidents, alert, now)` | 100 | conversion, une seule fois | `DuplicateIncidentError` |
| `get_incident(incidents, incident_id)` | 108 | recherche (casse ignorée) | `IncidentNotFoundError` |
| `change_status(incidents, incident_id, new_status, now, comment)` | 117 | transition + historique | `InvalidTransitionError` |
| `alert_to_dict` / `alert_from_dict` / `incident_to_dict` / `incident_from_dict` | 136-163 | conversions JSON | — |
| `export_supervision_csv(report, path)` | `rapports.py` 18 | CSV, une ligne par service | `ReportError` |
| `export_alerts_incidents_json(alerts, incidents, path)` | `rapports.py` 34 | JSON avec résumé | `ReportError` |
| `build_text_summary(...)` | `rapports.py` 51 | résumé (console et TXT) | — |

## 4. Extraits de code commentés

> Extraits de code : copiés du dépôt (v1.2.1) ; `...` signale une partie coupée. Toujours relire le passage complet dans le fichier.

### 4.1 La table des transitions (`models.py`, l. 68-72)

```python
ALLOWED_TRANSITIONS: dict[IncidentStatus, frozenset[IncidentStatus]] = {
    IncidentStatus.OPEN: frozenset({IncidentStatus.IN_PROGRESS}),
    IncidentStatus.IN_PROGRESS: frozenset({IncidentStatus.RESOLVED}),
    IncidentStatus.RESOLVED: frozenset(),
}
```

La règle métier est une **donnée**, pas une suite de `if`. Ajouter une transition = modifier une ligne.
`frozenset` : ensemble non modifiable (personne ne peut l'altérer par erreur).

### 4.2 Changer un statut (`incidents.py`, l. 117-130)

```python
incident = get_incident(incidents, incident_id)
allowed = ALLOWED_TRANSITIONS[incident.status]
if new_status not in allowed:
    possible = ", ".join(s.value for s in allowed) or "aucune (incident résolu)"
    raise InvalidTransitionError(
        f"{incident.incident_id} : transition {incident.status.value} -> {new_status.value} interdite "
        f"(possible : {possible})")
incident.history.append(StatusChange(incident.status, new_status, now, comment))
incident.status = new_status
incident.updated_at = now
return incident
```

- On **vérifie avant de modifier** : en cas de refus, l'incident reste intact (test `test_t25_…`).
- `history` garde chaque changement daté ; `updated_at` = date de dernière modification (CDC F4).
- `now` est un **paramètre** : les tests fixent la date, le programme passe `datetime.now(timezone.utc)`
  (`commandes.now`, l. 49).
- Preuve réelle (jeu inédit) : `incidents --status INC-0001 OPEN` sur un incident IN_PROGRESS →
  « transition IN_PROGRESS -> OPEN interdite (possible : RESOLVED) », code 1.

### 4.3 Une alerte → au plus un incident (`incidents.py`, l. 86-105)

```python
numbers = [int(i.incident_id.split("-")[1]) for i in incidents if i.incident_id.startswith("INC-")]
incident = Incident(
    incident_id=f"INC-{max(numbers, default=0) + 1:04d}",
    description=description, severity=severity, status=IncidentStatus.OPEN,
    created_at=now, updated_at=now, alert_id=alert_id,
    history=[StatusChange(None, IncidentStatus.OPEN, now, "création")],
)
...
for incident in incidents:
    if incident.alert_id == alert.alert_id:
        raise DuplicateIncidentError(f"l'alerte {alert.alert_id} a déjà l'incident {incident.incident_id}")
```

- `max(numbers, default=0) + 1` : numéro suivant, même si la liste est vide.
- `:04d` : formatage sur 4 chiffres (`INC-0001`).
- Le lien `alert_id` empêche les doublons d'incidents lors d'un lancement répété (CDC F5).

### 4.4 Écriture atomique (`incidents.py`, l. 31-46)

```python
with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, suffix=".tmp", delete=False) as temp:
    temp_name = temp.name
    json.dump(data, temp, ensure_ascii=False, indent=2)
    temp.flush()
    os.fsync(temp.fileno())  # données réellement écrites sur le disque
os.replace(temp_name, path)  # remplacement atomique
```

- On écrit d'abord un fichier **temporaire dans le même dossier**, puis `os.replace` le substitue d'un coup.
  Si le programme s'arrête au milieu, l'ancien `incidents.json` est **intact** (CDC F5 : « les données existantes
  ne doivent pas être perdues »).
- En cas d'erreur, le fichier temporaire est supprimé (l. 43-46) : test `test_failed_write_keeps_old_file_and_leaves_no_temp_file`.
- `ensure_ascii=False` : les accents restent lisibles dans le JSON.

### 4.5 Relire sans jamais écraser un fichier corrompu (`incidents.py`, l. 175-192)

```python
if not path.exists():
    return []
try:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    items = data[key]
    ...
    for item in items:
        converter(item)          # vérifie que chaque élément est convertible
    return items
except (OSError, ValueError, KeyError, TypeError) as exc:
    raise PersistenceError(f"fichier de sauvegarde illisible : {path} (...). Il n'a pas été modifié : corrigez-le ou déplacez-le.") from exc
```

Fichier absent = premier lancement (liste vide). Fichier présent mais illisible = **erreur**, et le programme
s'arrête **avant** toute réécriture : on ne remplace jamais des données qu'on n'a pas su lire.

### 4.6 Dates et JSON (`incidents.py`, l. 147-169)

```python
"created_at": incident.created_at.isoformat(),          # objet → texte "2026-12-05T18:58:40+00:00"
...
datetime.fromisoformat(data["created_at"])               # texte → objet
```

JSON ne connaît pas les dates : on les stocke en **texte ISO 8601** (avec fuseau) et on les reconvertit au chargement.
Les énumérations sont stockées par leur valeur (`"OPEN"`) et reconverties par `IncidentStatus("OPEN")`.

### 4.7 Le résumé texte (`rapports.py`, l. 60-92, extrait)

```python
down = [r for r in supervision.results if r.status is not ServiceStatus.UP]
...
suspects: dict[str, set[str]] = {}
for alert in alerts:
    suspects.setdefault(alert.ip, set()).add(alert.rule)
...
not_resolved = [i for i in incidents if i.status is not IncidentStatus.RESOLVED]
opened = sum(1 for i in incidents if i.status is IncidentStatus.OPEN)
```

Les 4 rubriques exigées par le CDC F5 : services indisponibles (DOWN **et** ERROR), IP suspectes (avec leurs
règles), incidents non résolus (dont ouverts), anomalies. La même fonction sert à la console (anomalies limitées
par `display.max_anomalies`) et au fichier `resume.txt` (toutes).

## 5. Notions Python

`dataclass` modifiable (`Incident`) ou figée (`Alert`), `enum`, dictionnaire de `frozenset`, exceptions personnalisées,
`tempfile`, `os.replace`, `os.fsync`, `json.dump(ensure_ascii=False, indent=2)`, `datetime.isoformat` /
`fromisoformat`, `csv.writer` avec `newline=""`, compréhensions, `sum(1 for …)`, `max(…, default=0)`, f-strings `:04d`.

## 6. Commandes

```bash
python main.py incidents                                    # liste + alertes sans incident
python main.py incidents --convert 1                        # alerte n°1 → INC-0001
python main.py incidents --status INC-0001 IN_PROGRESS --comment "analyse en cours"
python main.py incidents --show 1                           # « 1 » = INC-0001
python main.py incidents --status INC-0001 OPEN             # refusé, code 1
python main.py incidents --show INC-0099                    # inconnu, code 1
python main.py report                                       # 3 fichiers dans out/
python -m unittest tests.test_incidents tests.test_rapports -v
```

## 7. Tests à connaître

| Test | Type | Ce qu'il prouve |
|---|---|---|
| `IncidentLifecycleTest.test_t24_valid_transitions_update_date_and_history` | nominal | dates et historique |
| `IncidentLifecycleTest.test_t25_forbidden_transitions_leave_incident_unchanged` | erreur | refus sans modification |
| `IncidentLifecycleTest.test_t26_unknown_incident_creates_nothing` | erreur | identifiant inconnu |
| `IncidentLifecycleTest.test_t28_alert_cannot_be_converted_twice` | limite | pas de doublon d'incident |
| `PersistenceTest.test_t27_incidents_survive_a_restart` | intégration | redémarrage |
| `PersistenceTest.test_t27b_corrupted_file_is_reported_and_never_overwritten` | erreur | fichier corrompu préservé |
| `PersistenceTest.test_failed_write_keeps_old_file_and_leaves_no_temp_file` | erreur | atomicité |
| `AlertMergeTest.test_t22_reanalysis_adds_nothing` | limite | fusion sans doublon |
| `tests/test_rapports.py` `ExportTest.test_t29_supervision_csv`, `test_t30_json_report`, `test_t30_text_summary` | nominal | les 3 rapports |
| `tests/test_cli.py` `EndToEndTest.test_incident_workflow_survives_restart` | CLI / intégration | parcours complet en processus |

## 8. Démonstration à préparer (2 min)

1. Après l'analyse de C : `incidents --convert 1` → INC-0001 (OPEN).
2. `incidents --status 1 IN_PROGRESS --comment "analyse en cours"`.
3. **Relancer** le programme : `incidents --show 1` → statut et historique retrouvés.
4. `incidents --status INC-0001 OPEN` → refus clair.
5. `report` → résumé + `supervision.csv`, `alertes-incidents.json`, `resume.txt`. Ouvrir le JSON.

## 9. Anomalie relevée pendant l'audit : ANO-AUDIT-003 (corrigée en v1.2.1)

| Champ | Valeur |
|---|---|
| Titre | un identifiant d'incident non numérique dans `incidents.json` bloque la création d'incident |
| Fichier / ligne | `src/incidents.py` l. 89 (`int(i.incident_id.split("-")[1])`) |
| Reproduction | éditer `incidents.json` à la main : `"incident_id": "INC-ABC"` (le fichier reste « valide » pour `_load_list`), puis `incidents --convert 1` |
| Obtenu | `Erreur inattendue (ValueError) : invalid literal for int() with base 10: 'ABC'`, code 1 (pas de trace, rien n'est écrit) |
| Attendu | soit un message métier clair au chargement (« identifiant d'incident invalide »), soit l'identifiant ignoré dans la numérotation |
| Impact | faible : nécessite une modification manuelle du fichier ; aucune donnée perdue |
| Comportement choisi (v1.2.1) | `incident_from_dict` vérifie le format `INC-<chiffres 0-9>` ; sinon `ValueError`, que `_load_list` transforme en `PersistenceError` : le fichier est signalé **illisible**, comme un JSON corrompu. Rien n'est supprimé, écrasé ni renuméroté ; aucun identifiant n'est généré, donc aucun doublon |
| Résultat après correction | CLI : `Erreur : fichier de sauvegarde illisible : … (ValueError: identifiant d'incident invalide : 'INC-ABC' (format attendu : INC-0001)). Il n'a pas été modifié : corrigez-le ou déplacez-le.`, code 1 ; web : page d'erreur 400 |
| Tests de non-régression | `PersistenceTest.test_t27c_malformed_incident_id_is_reported_and_never_overwritten` (6 identifiants invalides, fichier identique octet pour octet) ; `test_cli` : `test_malformed_incident_id_gives_clear_error_and_keeps_file` ; `test_web` : `ErrorPagesTest.test_malformed_incident_id_gives_clear_error` — tous en échec avant, réussis après |
| Pourquoi ce choix | ignorer l'identifiant dans la numérotation aurait pu produire un doublon ; supprimer l'incident aurait perdu une donnée. Refuser le fichier sans le toucher est la règle déjà appliquée aux fichiers corrompus |

## 10. Questions et exercices

- Questions : [`09-QUESTIONS-SOUTENANCE.md`](09-QUESTIONS-SOUTENANCE.md) §D.
- Exercices : [`10-EXERCICES-PRATIQUES.md`](10-EXERCICES-PRATIQUES.md) D1 à D3.

## 11. Check-list de D

- [ ] Je sais expliquer `ALLOWED_TRANSITIONS` et `change_status` ligne par ligne.
- [ ] Je sais expliquer pourquoi une alerte ne donne qu'un incident.
- [ ] Je sais expliquer `tempfile` + `os.replace` et ce qui se passe en cas de coupure.
- [ ] Je sais expliquer pourquoi un fichier corrompu n'est jamais écrasé.
- [ ] Je sais montrer `isoformat` / `fromisoformat`.
- [ ] Je sais générer et commenter les 3 rapports.
- [ ] Je sais rejouer le redémarrage devant le jury.
- [ ] Je connais le parcours complet d'une donnée (fiche `06`).
