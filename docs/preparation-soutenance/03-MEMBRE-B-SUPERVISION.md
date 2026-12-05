# 03 — Membre B : supervision des services

CDC §8 : « Membre B — Supervision : contrôles TCP et mode simulation. »
CDC F2 : « Le mode simulation est **obligatoire** et doit fonctionner sans réseau. […] Les contrôles TCP réels sont
**facultatifs** et uniquement sur des cibles autorisées. »

## 0. À dire clairement : il n'y a PAS de contrôle TCP réel dans Sentinel

| Question | Réponse vérifiée dans le code |
|---|---|
| Existe-t-il un contrôle TCP réel ? | **Non.** Aucun module de `src/` n'importe `socket` ; aucun appel réseau. |
| Où est-ce visible ? | `src/config.py` l. 29-31 : `SUPPORTED_SUPERVISION_MODES = ("simulation",)` — tout autre mode est refusé (l. 114-119). `README.md` « Limites connues » : « Supervision uniquement simulée (contrôle TCP réel non réalisé : extension facultative) ». |
| Est-ce conforme au CDC ? | **Oui.** F2 exige le mode simulation ; le TCP réel est facultatif (F2 et §15 « Extensions facultatives »). |
| Le champ `timeout` des services sert-il ? | Il est **lu et validé** (`inventory._parse_service`, l. 190-196) et stocké dans `Service.timeout_seconds`, car le CDC F1 l'exige dans l'inventaire. Il **n'est pas utilisé** par la simulation. Il servirait à un futur contrôle réel. |

À l'oral : **ne jamais** dire que Sentinel « teste les ports ». Dire : « Sentinel **lit** des résultats simulés ;
le contrôle réel est une extension facultative non réalisée. Voici comment il fonctionnerait. »

### Principe d'un contrôle TCP (connaissance, pas une fonctionnalité du projet)

Support S3 §2 : une connexion TCP réussie prouve seulement que le port **accepte** la connexion, pas que le service
fonctionne. Exemple **du support S3**, à essayer **uniquement sur `127.0.0.1`**, dans un dossier séparé
(`demo_assr/`, jamais dans Sentinel) :

```python
import socket

def tester_port(ip, port):
    try:
        with socket.create_connection((ip, port), timeout=2):
            return True
    except OSError:          # refus, délai dépassé, hôte injoignable...
        return False
```

Démarrer un service local de test : `python -m http.server 8765 --bind 127.0.0.1`, puis `tester_port("127.0.0.1", 8765)`
→ `True` ; serveur arrêté → `False`. Aucune autre cible (CDC §3 : « aucun scan », cibles de laboratoire ou autorisées).

Si l'enseignant demande « comment l'ajouteriez-vous ? » : un mode `"tcp"` dans `SUPPORTED_SUPERVISION_MODES`, une
fonction qui produit les **mêmes** `SupervisionResult` (UP si connexion, DOWN si `ConnectionRefusedError`,
ERROR si délai dépassé), en utilisant `service.timeout_seconds`. Le reste (bilans, rapports) ne change pas,
car il ne dépend que des `SupervisionResult`.

## 1. Objectifs

B sait :
1. expliquer le format du scénario JSON et ce qui est rejeté ;
2. expliquer comment chaque service de l'inventaire reçoit **un** statut (plus récent ; à égalité, le pire ;
   absent → ERROR) ;
3. calculer à la main les bilans par machine et global, et justifier l'absence de division par zéro ;
4. montrer qu'on change le résultat **en changeant le fichier**, pas le code.

## 2. Fichiers

| Fichier | Rôle |
|---|---|
| `src/supervision.py` | F2 : lecture du scénario, simulation, bilans |
| `src/models.py` | `ServiceStatus` (l. 34), `SupervisionResult` (l. 136), `StatusCounts` (l. 148), `SupervisionReport` (l. 171) |
| `src/commandes.py` | `run_supervision` (l. 85), `_supervise` (l. 107) : appel et affichage |
| `data/scenarios.json`, `donnees_inedites/scenarios.json` | scénarios |
| `tests/test_supervision.py` | 11 tests |

## 3. Fonctions principales

| Fonction | Ligne | Rôle |
|---|---|---|
| `load_scenarios(path, default_tz)` | 26 | lit le JSON → `(résultats valides, anomalies)` ; `ScenarioError` si fichier absent / JSON invalide / pas de liste `results` |
| `_parse_entry(entry, default_tz)` | 95 | une entrée → `SupervisionResult` ou `ValueError` avec une raison |
| `run_simulation(machines, scenarios)` | 53 | associe chaque service à un résultat, compte UP/DOWN/ERROR |
| `_choose(candidates, anomalies)` | 119 | choisit le résultat retenu, signale les conflits |
| `_count(counts, status)` | 132 | incrémente le bon compteur |
| `StatusCounts.availability_rate` | `models.py` 160 | `up / total`, ou `None` si `total == 0` |

## 4. Extraits de code commentés

> Extraits de code : copiés du dépôt (v1.2.0) ; `...` signale une partie coupée. Toujours relire le passage complet dans le fichier.

### 4.1 Format du scénario (`data/scenarios.json`)

```json
{"results": [
  {"machine_id": "srv-web-01", "port": 443, "timestamp": "2026-11-30T09:00:00+00:00",
   "status": "DOWN", "detail": "connexion refusée (simulée)"}
]}
```

### 4.2 Une entrée invalide devient une anomalie (`supervision.py`, l. 44-50)

```python
results, anomalies = [], []
for number, entry in enumerate(data["results"], start=1):
    try:
        results.append(_parse_entry(entry, default_tz))
    except ValueError as exc:
        anomalies.append(Anomaly(path.name, f"résultat #{number}", str(exc), "INVALID_SCENARIO"))
return results, anomalies
```

- Le `try/except` est **dans** la boucle : une entrée fausse n'arrête pas les suivantes.
- La fonction renvoie un **tuple** de deux listes (déballé par `scenarios, anomalies = …`).
- Jeu inédit : résultat #9 (`"status": "PEUT-ETRE"`) et #10 (`{"machine_id": "M03"}` sans port) → 2 anomalies.

### 4.3 Valider une entrée (`supervision.py`, l. 102-116, extrait)

```python
port = entry.get("port")
if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
    raise ValueError(f"port invalide : {port}")
try:
    status = ServiceStatus(str(entry.get("status")).upper())
except ValueError:
    raise ValueError(f"statut inconnu : {entry.get('status')} (UP, DOWN ou ERROR)") from None
...
timestamp = datetime.fromisoformat(str(entry.get("timestamp")))
if timestamp.tzinfo is None:
    timestamp = timestamp.replace(tzinfo=default_tz)
```

- `ServiceStatus("up".upper())` : l'énumération convertit le texte ; valeur inconnue → `ValueError`.
- `from None` : on masque l'erreur interne pour garder un message simple.
- Date **sans fuseau** (jeu inédit : `2026-11-30T10:00:00`) → on applique le fuseau de `config.json`
  (`logs.default_timezone`, `+01:00` pour le jeu inédit). Toutes les dates sont ainsi comparables.

### 4.4 Associer services et résultats (`supervision.py`, l. 55-87)

```python
expected = {(machine.machine_id, service.port) for machine in machines for service in machine.services}

by_target: dict[tuple[str, int], list[SupervisionResult]] = {}
for result in scenarios:
    target = (result.machine_id, result.port)
    if target not in expected:
        report.anomalies.append(Anomaly(..., "UNKNOWN_TARGET"))
        continue
    by_target.setdefault(target, []).append(result)

for machine in machines:
    counts = report.per_machine.setdefault(machine.machine_id, StatusCounts())
    for service in machine.services:
        candidates = by_target.get((machine.machine_id, service.port), [])
        if not candidates:
            chosen = SupervisionResult(machine.machine_id, service.port, None, ServiceStatus.ERROR,
                                       service.name, "aucun résultat dans le scénario")
            report.anomalies.append(Anomaly(..., "MISSING_SCENARIO"))
        else:
            chosen = _choose(candidates, report.anomalies)
            ...
        report.results.append(chosen)
        _count(counts, chosen.status)
        _count(report.overall, chosen.status)
```

- `expected` est un **ensemble** construit par compréhension double : tous les couples (machine, port) attendus.
- `setdefault(clé, [])` : crée la liste si elle n'existe pas, puis on y ajoute — regroupement en une ligne.
- La boucle principale part de **l'inventaire** (pas du scénario) : chaque service attendu a exactement **un**
  statut, même s'il n'a aucun résultat (→ ERROR). C'est le cas limite CDC §6 « Service inaccessible ».
- Chaque statut est compté deux fois : dans la machine (`counts`) et dans le global (`report.overall`).

### 4.5 Choisir le résultat retenu (`supervision.py`, l. 23 et 119-129)

```python
STATUS_SEVERITY = {ServiceStatus.UP: 0, ServiceStatus.DOWN: 1, ServiceStatus.ERROR: 2}

latest_time = max(result.timestamp for result in candidates)
latest = [result for result in candidates if result.timestamp == latest_time]
chosen = max(latest, key=lambda result: STATUS_SEVERITY[result.status])
if len({result.status for result in latest}) > 1:
    anomalies.append(Anomaly(..., "CONFLICTING_RESULTS"))
```

- `max(…, key=…)` : `key` dit **comment comparer** (ici, par gravité).
- Exemples du jeu inédit : M02:22 a DOWN à 09:00 et UP à 10:00 → **UP** (le plus récent) ;
  M03:22 a UP et DOWN à 10:00 → **DOWN** (le pire) + anomalie `CONFLICTING_RESULTS`.

### 4.6 Pas de division par zéro (`models.py`, l. 159-167)

```python
@property
def availability_rate(self) -> float | None:
    if self.total == 0:
        return None
    return self.up / self.total
```

`@property` : on écrit `counts.availability_rate` sans parenthèses. Inventaire vide → `None`, affiché `n/a`
(`commandes._percent`, l. 115). Cas limite CDC §6 « Inventaire vide ».

## 5. Calcul à refaire à la main (jeu inédit)

| Machine | Services | Statuts retenus | UP / total |
|---|---|---|---|
| M01 | http 80, https 443, ssh 22 | UP, DOWN, UP | 2/3 = 67 % |
| M02 | mysql 3306, ssh 22 | ERROR, UP | 1/2 = 50 % |
| M03 | ssh 22 | DOWN (conflit) | 0/1 = 0 % |
| M04 | dns 53 | ERROR (aucun résultat) | 0/1 = 0 % |
| **Global** | 7 | 3 UP, 2 DOWN, 2 ERROR | 3/7 = **43 %** |

Données de démonstration (`data/`) : 7 services, 4 UP, 2 DOWN, 1 ERROR → **57 %**.

## 6. Notions Python

Dictionnaires et `setdefault`, ensembles, compréhensions (simple et double), tuples comme clés, `max(…, key=lambda …)`,
`enum` (`StrEnum`), `datetime.fromisoformat`, fuseaux (`tzinfo`), `@property`, `try/except` dans une boucle,
`raise … from None`, `dataclass`.

## 7. Commandes

```bash
python main.py supervision
python main.py --config donnees_inedites/config.json supervision
python -m unittest tests.test_supervision -v
python -m unittest tests.test_supervision.RulesTest.test_t11b_same_time_contradictory_results_keep_the_worst -v
```

## 8. Tests à connaître

| Test | Type | Ce qu'il prouve |
|---|---|---|
| `DemoScenarioTest.test_t09_t10_t11_statuses` | nominal | UP / DOWN / ERROR lus dans le fichier |
| `DemoScenarioTest.test_most_recent_result_wins` | nominal | le plus récent l'emporte |
| `RulesTest.test_t11b_same_time_contradictory_results_keep_the_worst` | limite | à date égale, le pire + anomalie |
| `RulesTest.test_t11_service_without_scenario_is_error` | limite | absent → ERROR + `MISSING_SCENARIO` |
| `RulesTest.test_empty_inventory_has_no_division_by_zero` | limite | inventaire vide → `None` |
| `ScenarioFileTest.test_missing_file_and_invalid_json` | erreur | `ScenarioError` |
| `ScenarioFileTest.test_timestamp_without_timezone_uses_default` | limite | fuseau par défaut appliqué |

## 9. Démonstration à préparer (2 min)

1. `python main.py --config donnees_inedites/config.json supervision`.
2. Montrer M03 (conflit → DOWN), M04 (aucun résultat → ERROR), M02:22 (plus récent → UP), disponibilité 43 %.
3. Ouvrir `donnees_inedites/scenarios.json` et montrer les entrées #9 et #10 (anomalies).
4. Dire : « changer ce fichier change le résultat sans toucher au code ; aucun accès réseau ».

## 10. Questions et exercices

- Questions : [`09-QUESTIONS-SOUTENANCE.md`](09-QUESTIONS-SOUTENANCE.md) §B.
- Exercices : [`10-EXERCICES-PRATIQUES.md`](10-EXERCICES-PRATIQUES.md) B1 à B3.

## 11. Check-list de B

- [ ] Je dis clairement que le TCP réel **n'existe pas** et pourquoi c'est conforme.
- [ ] Je sais expliquer `socket.create_connection` et ses limites (sur localhost uniquement).
- [ ] Je sais expliquer les 3 règles de choix (plus récent, pire, absent → ERROR).
- [ ] Je sais recalculer 43 % et 57 %.
- [ ] Je sais expliquer `@property` et l'absence de division par zéro.
- [ ] Je sais lancer et expliquer `test_t11b_…`.
- [ ] Je connais le parcours complet d'une donnée (fiche `06`).
