# 11 — Corrections des exercices

> À lire **après** avoir cherché. Les extraits de code ci-dessous ont été **appliqués et exécutés** sur une copie
> du dépôt le 05/12/2026 : sur la v1.2.0 (A1, A2, A3, B1, B2, C2, D1, D2, D3, E1 et ANO-AUDIT-002 ensemble : 220 tests)
> puis sur la **v1.2.1** (A1 à E1 ensemble : **228 tests**, tous verts avec et sans Flask) ; ils ne sont **pas**
> intégrés au projet.
> Une correction n'est qu'**une** solution possible : l'important est de savoir la justifier.

## A1 — Compter par environnement

Dans `src/commandes.py`, en haut : `from collections import Counter`. Dans `run_inventory`, juste avant
`print(format_anomalies(...))` :

```python
par_env = Counter(m.environment.value for m in result.machines)
print(key_values([(f"Machines {env}", n) for env, n in sorted(par_env.items())], options.color), file=out)
```

Jeu inédit : « Machines production : 3 », « Machines test : 1 ». `Counter` compte les occurrences ; `sorted` donne
un ordre stable (utile pour les tests).

## A2 — Test d'IP invalide

```python
def test_ip_out_of_range_is_rejected_and_others_kept(self):
    result = self.load([machine("m1", ip="10.0.0.256"), machine("m2", ip="192.0.2.2")])
    self.assertEqual([m.machine_id for m in result.machines], ["m2"])
    self.assertEqual(self.codes(result), ["INVALID_IP"])
```

Type : **erreur** (entrée problématique) + preuve que le traitement **continue** (m2 conservée).

## A3 — Option `--ip` pour `analyze`

`src/commandes.py`, dans `RunOptions` : ajouter le champ `ip: str | None = None`.
`main.py`, dans `build_parser`, à côté des autres options de sous-commande :

```python
if feature.command == "analyze":
    sub.add_argument("--ip", help="n'afficher les statistiques que pour cette adresse IP")
```

et dans `options_from_args` : ajouter `ip=getattr(args, "ip", None)` aux arguments de `RunOptions(...)`.
Dans `run_analyze`, après le calcul des alertes :

```python
events = [e for e in result.events if e.ip == options.ip] if options.ip else result.events
stats = logs.compute_failure_stats(events)
...
print(format_table(["IP", "Échecs"], logs.top_failing_ips(events, 3), color=options.color), file=out)
```

Justification : la détection continue de porter sur **tous** les événements (une règle ne doit pas changer selon
l'affichage) ; seul l'affichage est filtré. Essai : `python main.py --config donnees_inedites/config.json analyze --ip 192.0.2.50`.

## B1 — Calcul à la main

| Service | Candidats | Retenu | Anomalie |
|---|---|---|---|
| W:22 | UP 09:00, ERROR 08:00 | **UP** (le plus récent) | — |
| W:80 | DOWN 09:00, UP 09:00 | **DOWN** (même date → le pire) | `CONFLICTING_RESULTS` |
| X:22 | — | ignoré | `UNKNOWN_TARGET` (machine absente de l'inventaire) |

Disponibilité de W : 1 UP sur 2 = **50 %**. Vérification :

```python
from datetime import datetime, timezone
from src.models import Machine, Service, Environment, SupervisionResult, ServiceStatus as S
from src.supervision import run_simulation
t = lambda h: datetime(2026, 11, 30, h, tzinfo=timezone.utc)
w = Machine("W", "w", "192.0.2.1", Environment.TEST, (Service("ssh", 22, 3), Service("http", 80, 3)))
r = run_simulation([w], [SupervisionResult("W", 22, t(9), S.UP), SupervisionResult("W", 22, t(8), S.ERROR),
                         SupervisionResult("W", 80, t(9), S.DOWN), SupervisionResult("W", 80, t(9), S.UP),
                         SupervisionResult("X", 22, t(9), S.UP)])
print([x.status.value for x in r.results], [a.code for a in r.anomalies], r.per_machine["W"].availability_rate)
# ['UP', 'DOWN'] ['UNKNOWN_TARGET', 'CONFLICTING_RESULTS'] 0.5
```

## B2 — Disponibilité 2/3

```python
def test_availability_two_thirds(self):
    machine = Machine("web", "web", "192.0.2.1", Environment.PRODUCTION,
                      (Service("ssh", 22, 3), Service("http", 80, 3), Service("https", 443, 3)))
    report = supervision.run_simulation([machine], [result("UP", port=22), result("UP", port=80),
                                                    result("DOWN", port=443)])
    self.assertAlmostEqual(report.per_machine["web"].availability_rate, 2 / 3)
```

(`result(...)` est l'aide déjà définie en haut de `tests/test_supervision.py` ; importer `Machine`, `Service`,
`Environment` depuis `src.models` si nécessaire.) `assertAlmostEqual` car 2/3 n'est pas représentable exactement
en virgule flottante.

## B3 — Principe TCP (réponse attendue)

1. Ajouter `"tcp"` à `SUPPORTED_SUPERVISION_MODES` (`config.py`).
2. Écrire `check_services(machines) -> list[SupervisionResult]` : pour chaque service, `socket.create_connection`
   avec `timeout=service.timeout_seconds` → UP ; `ConnectionRefusedError` → DOWN ; `TimeoutError` / autre `OSError` → ERROR.
3. Dans `commandes._supervise`, si le mode est `"tcp"`, utiliser ces résultats **au lieu** de `load_scenarios`.
4. `run_simulation` reçoit alors ces résultats : bilans et rapports inchangés.
5. Restreindre aux cibles autorisées (CDC §3) et garder la simulation par défaut ; tests avec un serveur local seulement.

## C1 — Déroulé R1 (N = 3, M = 5 min)

- Départ 10:00:00 : 10:02:00 (2 min) et 10:05:00 (5 min pile, **inclus**) sont dans la fenêtre ; 10:05:01 non.
  Rafale = 3 échecs ≥ 3 → **alerte 1**, datée de 10:05:00 (3e échec, moment où le seuil est atteint).
- On reprend **après** la rafale, à 10:05:01 : l'échec suivant (10:20:00) est trop loin → 1 seul échec.
- Départ 10:20:00 : 10:21:00 → 2 échecs < 3 → rien.

**Une seule alerte.** Remarque : 10:02, 10:05:00 et 10:05:01 forment aussi 3 échecs en 5 min, mais ils
chevauchent la rafale déjà signalée : l'algorithme évite volontairement les alertes en cascade (`start = end + 1`,
`logs.py` l. 161).

## C2 — Contre-exemple R2

```python
def test_four_failures_then_success(self):
    lines = [line(f"09:0{i}:00", user="deploy", ip="198.51.100.23") for i in range(4)]
    lines.append(line("09:05:00", user="deploy", ip="198.51.100.23", ok=True))
    self.assertEqual(self.r2(lines), [])                                                 # seuil 5
    self.assertEqual(len(self.r2(lines, RuleConfig(True, 4, 10, Severity.CRITICAL))), 1)  # seuil 4
```

C'est à la fois un **contre-exemple** (CDC §11) et un test de **seuil exact** (4 échecs, seuil 4).

## C3 — `>=` remplacé par `>`

Résultat réel (copie du dépôt) : **11 tests échouent**, dont `test_t16a_exact_threshold_triggers`,
`test_t18a_exact_window_is_included`, `test_t16_r1_triggered_on_demo_log`, `test_t22g_…`, `test_t22c_…`,
trois tests de fusion d'alertes (`test_t22_…`, `test_t22b_…`, `test_t22h_…`) et trois tests CLI
(`test_repeated_analysis_creates_no_duplicate`, `test_report_creates_three_files`, `UnseenDataTest.test_expected_results`).

Pourquoi : avec `>`, il faut **6** échecs pour un seuil de 5 ; tous les cas « seuil exact » (5 échecs) ne
déclenchent plus. Les tests d'intégration échouent aussi car les alertes attendues des jeux de données disparaissent.
Leçon : un seul caractère change le comportement métier, et ce sont les **tests limites** qui le détectent.
Restaurer : `git restore src/logs.py`.

## D1 — IN_PROGRESS → IN_PROGRESS refusé

```python
def test_same_status_twice_is_refused(self):
    incidents = []
    inc.create_incident(incidents, "manuel", Severity.LOW, NOW)
    inc.change_status(incidents, "INC-0001", IncidentStatus.IN_PROGRESS, NOW)
    with self.assertRaises(InvalidTransitionError):
        inc.change_status(incidents, "INC-0001", IncidentStatus.IN_PROGRESS, NOW)
    self.assertEqual(len(incidents[0].history), 2)          # création + 1 transition, rien de plus
```

Pourquoi ça marche : `ALLOWED_TRANSITIONS[IN_PROGRESS]` ne contient que `RESOLVED`, et la vérification a lieu
**avant** toute modification (`incidents.py` l. 121-126).

## D2 — « Incidents résolus : N »

Dans `build_text_summary`, juste après la ligne des incidents non résolus (`rapports.py` l. 84-85) :

```python
resolved = sum(1 for i in incidents if i.status is IncidentStatus.RESOLVED)
lines.append(f"Incidents résolus : {resolved}")
```

Assertion à ajouter dans `test_t30_text_summary` : `self.assertIn("Incidents résolus : 0", text)`.

## D3 — Colonne `disponible` dans le CSV

Dans `export_supervision_csv` (`rapports.py` l. 25-28) :

```python
writer.writerow(["machine_id", "service", "port", "statut", "horodatage", "detail", "disponible"])
for r in report.results:
    writer.writerow([r.machine_id, r.service_name or "", r.port, r.status.value,
                     r.timestamp.isoformat() if r.timestamp else "", r.detail,
                     "oui" if r.status is ServiceStatus.UP else "non"])
```

Le test existant lit le CSV par **nom de colonne** (`csv.DictReader`) : il reste vert. Ajouter
`self.assertEqual(rows[2]["disponible"], "non")` (la 3e ligne est DOWN). Penser à régénérer `docs/exemples/` si
la modification est conservée.

## E1 — Règle R3 (une IP, plusieurs comptes)

Dans `src/logs.py` (les imports et `_group`, `_alert_id`, `_hm` existent déjà) :

```python
def detect_r3(events: list[SshEvent], rule: RuleConfig) -> list[Alert]:
    """R3 : une même IP essaie au moins N comptes différents (échecs) en M minutes. Une alerte par IP."""
    if not rule.enabled:
        return []
    window = timedelta(minutes=rule.window_minutes)
    alerts = []
    for ip, failures in _group(events, SshEventType.FAILURE, key=lambda e: e.ip).items():
        for start, first in enumerate(failures):
            inside = [f for f in failures[start:] if f.timestamp - first.timestamp <= window]
            users = {f.user for f in inside}
            if len(users) >= rule.failure_threshold:
                alerts.append(Alert(_alert_id("R3", ip, "", first.event_id), "R3", inside[-1].timestamp, ip,
                                    rule.severity, f"{len(users)} comptes essayés depuis {ip} entre {_hm(inside[0])} "
                                    f"et {_hm(inside[-1])} (seuil : {rule.failure_threshold} en {rule.window_minutes} min)",
                                    tuple(f.event_id for f in inside)))
                break                       # une alerte par IP suffit pour l'exercice
    return sorted(alerts, key=lambda a: (a.timestamp, a.ip))
```

Test (dans `R1Test` ou une nouvelle classe de `tests/test_logs.py`) :

```python
def test_r3_several_accounts(self):
    lines = [line(f"08:0{i}:00", user=f"user{i}") for i in range(5)]
    parsed = self.parse(lines).events
    self.assertEqual(len(logs.detect_r3(parsed, RULE)), 1)          # 5 comptes, seuil 5
    self.assertEqual(logs.detect_r3(parsed[:4], RULE), [])          # 4 comptes : rien
```

Intégration (à expliquer, pas à coder) : clé `detection.r3` dans `config.json` et `config.parse_config`
(`r3=_parse_rule(...)`, champ `r3` dans `AppConfig`), appel dans `commandes.run_analyze`, cas `"R3"` dans
`incidents._same_alert` si l'on veut la même fusion que R1, mise à jour de la documentation et du test de contrat
(`tests/test_logs.py` `ContractTest`).

## E2 — Le test défaillant

C'est le **test** qui est faux. 08:41:00 est à 11 minutes de 08:30:00 : aucune fenêtre de 10 minutes ne contient
les 5 échecs (08:30-08:38 = 4 ; 08:32-08:41 = 4). Le code respecte le CDC (« N échecs en M minutes »). Correction :
soit attendre 0 alerte (`assertEqual(..., [])`), soit mettre le dernier échec à `08:40:00` pour tester la borne
incluse (c'est exactement `test_t18a`). Leçon : un test rouge ne signifie pas toujours un code faux ; on vérifie
l'**exigence** avant de corriger.

## E3 / E4

Pas de correction unique : comparer vos sorties à celles de `12-SCENARIO-DEMONSTRATION.md` et au parcours de la
fiche 06 §2.

## ANO-AUDIT-002 — correction appliquée en v1.2.1

> La correction ci-dessous est **intégrée** au dépôt en v1.2.1 (branche `fix/pre-soutenance-robustness`), avec des
> tests plus complets : `ValidationTest.test_t05d_port_written_as_text_csv` et `test_t05e_port_written_as_text_json`.
> Le test proposé ci-dessous reste un bon exercice de lecture.

`src/inventory.py` `_to_int` :

```python
if isinstance(value, str) and value.strip().isascii() and value.strip().isdigit():
```

`src/commandes.py` l. 259 et 267 : remplacer `ref.isdigit()` par `ref.isascii() and ref.isdigit()`.

Test de non-régression (classe `FileErrorsTest` de `tests/test_inventory.py`) :

```python
def test_csv_non_ascii_digit_port_is_rejected_alone(self):
    # ANO-AUDIT-002 : "²" passe str.isdigit() mais int("²") lève ValueError.
    path = self.folder / "inv.csv"
    path.write_text("machine_id,name,ip,environment,service_name,port,timeout\n"
                    "m1,web,192.0.2.1,production,http,80,\n"
                    "m2,db,192.0.2.2,test,sql,²,\n", encoding="utf-8")
    result = inventory.load_inventory(path, 3)
    self.assertEqual([m.machine_id for m in result.machines], ["m1"])
    self.assertIn("INVALID_SERVICE", [a.code for a in result.anomalies])
```

Vérifié sur une copie : **en échec avant** (`ValueError`), **réussi après** ; 215 tests OK avec et sans Flask ;
la reproduction CLI donne alors « Machines valides : 1 » + `INVALID_SERVICE` (code 0).
