# Membre D - incidents, persistance et rapports

**Responsabilité officielle :** gestion des alertes, création des incidents, transitions de statut, historique, persistance JSON et exports CSV, JSON et TXT.

> Pré-requis : lire `ASSR-Sentinel-Guide-Commun.md`. Ce dossier est autonome pour préparer la partie D.

## 1. Périmètre à présenter

Le membre D explique le passage d'une alerte de sécurité à un incident suivi dans le temps. L'application refuse les transitions impossibles, conserve un historique et écrit les fichiers JSON de manière atomique pour ne pas détruire une sauvegarde valable en cas d'échec.

## 2. Fichiers Python concernés

| Fichier | Rôle |
|---|---|
| `src/incidents.py` | alertes, incidents, persistance JSON et écriture atomique |
| `src/rapports.py` | exports CSV, JSON et TXT |
| `src/models.py` | `Incident`, `IncidentStatus`, `StatusChange`, `Alert`, transitions autorisées |
| `src/commandes.py` | `run_incidents`, conversion, changement de statut, `run_report` |
| `tests/test_incidents.py` | cycle de vie, sauvegarde, erreurs de persistance |
| `tests/test_rapports.py` | contenu et formats des exports |

Les fichiers runtime sont placés dans `out/`. Les exemples versionnés, à consulter sans les modifier, sont dans `docs/exemples/`.

## 3. Fonctions à maîtriser

| Fonction ou constante | Rôle |
|---|---|
| `write_json_atomic` | écrire sans remplacer l'ancien fichier avant succès |
| `load_incidents`, `save_incidents`, `_load_list` | lire et sauvegarder une liste JSON validée |
| `merge_alerts`, `_same_alert` | éviter les doublons d'alertes |
| `create_incident`, `create_incident_from_alert` | créer un identifiant et lier une alerte |
| `get_incident`, `change_status` | trouver l'incident et contrôler sa transition |
| `incident_to_dict`, `incident_from_dict` | conversion objet/Python vers JSON et retour |
| `export_supervision_csv`, `export_alerts_incidents_json`, `export_text_summary` | produire les trois formats demandés |

## 4. Extraits du code réel et explications simples

### Écriture JSON atomique - `src/incidents.py`

```python
def write_json_atomic(data: Any, path: Path) -> None:
    path = Path(path)
    temp_name = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, suffix=".tmp", delete=False) as temp:
            temp_name = temp.name
            json.dump(data, temp, ensure_ascii=False, indent=2)
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp_name, path)
    except (OSError, TypeError, ValueError) as exc:
        if temp_name and os.path.exists(temp_name):
            os.remove(temp_name)
        raise PersistenceError(f"écriture impossible de {path} : {exc}") from exc
```

Le JSON est d'abord écrit dans un fichier temporaire du même dossier. `os.replace` remplace ensuite le fichier cible en une opération. Si une erreur arrive avant ce remplacement, l'ancien fichier reste intact et le temporaire est nettoyé.

### Création d'un incident lié à une alerte - `src/incidents.py`

```python
def create_incident_from_alert(incidents: list[Incident], alert: Alert, now: datetime) -> Incident:
    for incident in incidents:
        if incident.alert_id == alert.alert_id:
            raise DuplicateIncidentError(f"l'alerte {alert.alert_id} a déjà l'incident {incident.incident_id}")
    return create_incident(incidents, f"[{alert.rule}] {alert.description}", alert.severity, now, alert.alert_id)
```

Avant de créer un incident, le code parcourt les incidents existants pour vérifier qu'ils ne portent pas déjà le même `alert_id`. Une même alerte ne produit donc pas deux incidents. La fonction délègue ensuite la création d'identifiant à `create_incident`.

### Transition et historique - `src/incidents.py`

```python
def change_status(incidents: list[Incident], incident_id: str, new_status: IncidentStatus, now: datetime,
                  comment: str = "") -> Incident:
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

La table `ALLOWED_TRANSITIONS` est la règle métier. Si le nouveau statut n'est pas autorisé, une exception claire est levée avant toute modification. Sinon, une entrée est ajoutée à `history`, puis le statut et la date sont mis à jour.

### Export CSV de supervision - `src/rapports.py`

```python
def export_supervision_csv(report: SupervisionReport, path: Path) -> Path:
    path = Path(path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["machine_id", "service", "port", "statut", "horodatage", "detail"])
            for r in report.results:
                writer.writerow([r.machine_id, r.service_name or "", r.port, r.status.value,
                                 r.timestamp.isoformat() if r.timestamp else "", r.detail])
    except OSError as exc:
        raise ReportError(f"export CSV impossible ({path}) : {exc}") from exc
    return path
```

Le CSV contient une ligne par service, avec un en-tête constant. `newline=""` est la pratique recommandée avec le module `csv` pour éviter les lignes vides supplémentaires sur certains systèmes.

## 5. Notions Python à maîtriser

- `Path`, `json.dump` et `json.loads` : persistance de données structurées.
- `tempfile`, `os.fsync`, `os.replace` : stratégie d'écriture atomique.
- exceptions dédiées : prévenir l'utilisateur sans continuer sur une sauvegarde douteuse.
- `Enum` et dictionnaire de transitions : représenter une machine à états.
- liste d'objets et historique : conserver les transitions passées.
- module `csv` : exports structurés et portables.

## 6. Parcours des données

```text
Alert détectée -> merge_alerts -> out/alerts.json
      -> create_incident_from_alert -> Incident OPEN + history
      -> change_status -> IN_PROGRESS puis RESOLVED
      -> save_incidents -> out/incidents.json
      -> rapports CSV / JSON / TXT
```

Un fichier JSON illisible est signalé par `PersistenceError` et n'est jamais écrasé. Cette règle évite de perdre une sauvegarde qui pourrait encore être récupérée manuellement.

## 7. Tests automatisés à présenter

```powershell
python -m unittest tests.test_incidents tests.test_rapports -v
python -m unittest tests.test_incidents.IncidentLifecycleTest.test_t25_forbidden_transitions_leave_incident_unchanged -v
python -m unittest tests.test_incidents.PersistenceTest.test_t27_incidents_survive_a_restart -v
python -m unittest tests.test_incidents.PersistenceTest.test_failed_write_keeps_old_file_and_leaves_no_temp_file -v
python -m unittest tests.test_cli.EndToEndTest.test_incident_workflow_survives_restart -v
```

Le test d'écriture échouée est la preuve clé : le fichier précédent doit rester là, et aucun fichier temporaire ne doit rester dans le dossier.

## 8. Questions possibles du professeur

1. Pourquoi ne pas écrire directement dans `incidents.json` ?
2. À quoi sert `os.replace` dans cette fonction ?
3. Que se passe-t-il si l'alerte a déjà été convertie ?
4. Pourquoi garder un historique plutôt que seulement le statut final ?
5. Comment le code empêche-t-il une transition interdite ?
6. Pourquoi un JSON illisible ne doit-il pas être écrasé ?
7. Quels sont les contenus respectifs des exports CSV, JSON et TXT ?
8. Comment vérifier qu'un incident a survécu à un redémarrage ?

Les réponses développées sont dans `ASSR-Sentinel-Questions-Soutenance.md`.

## 9. Exercices pratiques à faire avant les corrections

- D1 : dessiner les transitions valides à partir de `OPEN`, `IN_PROGRESS`, `RESOLVED`.
- D2 : raconter une écriture atomique réussie puis une écriture qui échoue.
- D3 : déterminer si deux alertes doivent être fusionnées.
- D4 : relier chaque format de rapport à son usage possible.

Les énoncés complets sont dans `ASSR-Sentinel-Exercices.md`.

## 10. Partie individuelle de la démonstration - 2 minutes

| Élément | Contenu |
|---|---|
| Ce que je présente | création d'incident, transition, persistance et rapport |
| Commandes | `python main.py --no-color analyze`, puis `python main.py --no-color incidents`, puis `python main.py --no-color report` |
| Fichier à montrer | `src/incidents.py` puis `src/rapports.py` |
| Fonction à expliquer | `change_status` ou `write_json_atomic` |
| Résultat attendu | incident et historique visibles ; fichiers de rapport créés dans `out/` |
| Test à présenter | `PersistenceTest.test_failed_write_keeps_old_file_and_leaves_no_temp_file` |
| Question de relance | « Comment évitez-vous de perdre l'ancien fichier ? » |

Utiliser une copie de démonstration ou des données générées pendant la séance, jamais une donnée privée. Ne pas modifier le code source ni committer une sortie de démonstration.

## 11. Checklist de compréhension

- [ ] Je sais expliquer `tempfile -> fsync -> os.replace` dans l'ordre.
- [ ] Je connais le cycle de vie et l'historique d'un incident.
- [ ] Je sais distinguer la déduplication d'alertes de l'interdiction de doubler un incident.
- [ ] Je sais lancer les tests de persistance et expliquer leur utilité.
- [ ] Je sais dire ce que produit chaque export.
- [ ] J'ai lu les responsabilités A, B et C pour relier alertes, incidents et rapports.
