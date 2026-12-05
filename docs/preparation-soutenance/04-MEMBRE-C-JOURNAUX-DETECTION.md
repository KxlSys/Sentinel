# 04 — Membre C : journaux SSH et détection R1 / R2

CDC §8 : « Membre C — Journaux et détection : parsing, fenêtres temporelles, règles R1/R2. »
CDC §11 : « Démontrer une règle R1 avec événements à l'intérieur et à l'extérieur de la fenêtre temporelle.
Démontrer une règle R2 avec succès après échecs, puis un contre-exemple ne déclenchant pas d'alerte. »

## 1. Objectifs

C sait :
1. expliquer comment une ligne de texte devient un `SshEvent` (ou une ligne non reconnue **comptée**) ;
2. expliquer pourquoi l'ordre du fichier ne compte pas (tri par date) ;
3. dérouler R1 et R2 **à la main** sur un exemple, bornes comprises ;
4. expliquer la déduplication des événements et des alertes (CDC F3 : « documenter la méthode choisie ») ;
5. modifier un seuil dans le JSON et prouver que la détection change.

## 2. Fichiers

| Fichier | Rôle |
|---|---|
| `src/logs.py` | lecture, statistiques, R1, R2 |
| `src/models.py` | `SshEventType` (l. 42), `RuleConfig` (l. 186), `SshEvent` (l. 196), `LogParseResult` (l. 216), `FailureStats` (l. 231), `Alert` (l. 244) |
| `src/commandes.py` | `run_analyze` (l. 124) : analyse, fusion et sauvegarde des alertes, affichage |
| `src/incidents.py` | `merge_alerts` (l. 67), `_same_alert` (l. 189) : déduplication des alertes (partagé avec D) |
| `data/ssh.log`, `donnees_inedites/auth.log`, `donnees_inedites/vide.log` | journaux fictifs |
| `docs/formats-donnees.md` §5, `docs/contracts.md` §8 | formats reconnus, méthode de déduplication |
| `tests/test_logs.py` | 26 tests |

## 3. Fonctions principales

| Fonction | Ligne | Rôle |
|---|---|---|
| `parse_line(line, source_file, line_number, occurrence, default_year, default_tz)` | 46 | une ligne → `SshEvent` ou `None` |
| `_split(raw, default_year, default_tz)` | 198 | sépare horodatage et message (syslog **ou** ISO 8601) ; `None` si impossible |
| `parse_files(paths, default_year, default_tz)` | 63 | lit les fichiers, compte, déduplique, **trie** |
| `event_id(raw_line, occurrence)` | 104 | empreinte stable d'un événement |
| `compute_failure_stats(events)` | 114 | échecs par IP et par compte |
| `top_failing_ips(events, limit=3)` | 120 | les 3 IP avec le plus d'échecs |
| `detect_r1(events, rule)` | 132 | R1 : ≥ N échecs d'une IP en M minutes |
| `detect_r2(events, rule)` | 167 | R2 : succès après ≥ N échecs (même compte, même IP) en M minutes |
| `_group(events, event_type, key)` | 238 | regroupe par clé, chaque groupe trié par date |
| `_alert_id(rule, ip, user, anchor_event_id)` | 247 | identifiant stable d'une alerte |

## 4. Extraits de code commentés

> Extraits de code : copiés du dépôt (v1.2.0) ; `...` signale une partie coupée. Toujours relire le passage complet dans le fichier.

### 4.1 Les formats reconnus (`logs.py`, l. 28-38)

```python
SYSLOG_LINE = re.compile(
    r"^(?P<month>[A-Za-z]{3}) +(?P<day>\d{1,2}) (?P<time>\d{2}:\d{2}:\d{2}) \S+ (?P<program>[\w.-]+)(?:\[\d+\])?: (?P<message>.*)$")
ISO_LINE = re.compile(
    r"^(?P<timestamp>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?) \S+ "
    r"(?P<program>[\w.-]+)(?:\[\d+\])?: (?P<message>.*)$")
ACCEPTED = re.compile(r"^Accepted \S+ for (?P<user>\S+) from (?P<ip>\S+)(?: port \d+)?(?: .*)?$")          # M1
FAILED = re.compile(r"^Failed \S+ for (?:invalid user )?(?P<user>\S+) from (?P<ip>\S+)(?: port \d+)?(?: .*)?$")  # M2, M3
NOT_ALLOWED = re.compile(r"^User (?P<user>\S+) from (?P<ip>\S+) not allowed because .*$")                   # M4
```

- `(?P<nom>…)` : **groupe nommé** ; on lit ensuite `match["user"]`.
- `\S+` : un « mot » sans espace ; `(?: …)?` : partie facultative non capturée.
- Deux formats d'horodatage : syslog (`Nov 30 10:00:00`, **sans année** → `logs.default_year`) et ISO 8601
  (`2026-11-30T11:10:00`, avec ou sans fuseau).

Exemple réel (`donnees_inedites/auth.log`, ligne 6) :
`Nov 30 10:00:00 srv-web sshd[2001]: Failed password for root from 198.51.100.7 port 51001 ssh2`
→ `SshEvent(type=FAILURE, user="root", ip="198.51.100.7", timestamp=2026-11-30 10:00:00+01:00)`.

### 4.2 Une ligne → un événement (`logs.py`, l. 49-60)

```python
raw = line.rstrip("\r\n").rstrip()
parts = _split(raw, default_year, default_tz)
if parts is None:
    return None
timestamp, message = parts
for pattern, event_type in ((ACCEPTED, SshEventType.SUCCESS), (FAILED, SshEventType.FAILURE),
                            (NOT_ALLOWED, SshEventType.FAILURE)):
    match = pattern.match(message)
    if match and _is_ip(match["ip"]):
        return SshEvent(event_id(raw, occurrence), timestamp, match["ip"], match["user"],
                        event_type, source_file, line_number, raw)
return None
```

- On essaie les motifs dans l'ordre ; le premier qui correspond **et** dont l'IP est valide gagne.
- `None` = « pas un événement de connexion » : l'appelant décide s'il s'agit d'une ligne non reconnue.
- `_split` refuse aussi les dates impossibles (`Nov 99 25:00:00`, ligne 24 du jeu inédit) grâce au
  `try/except ValueError` autour de `datetime(...)` (l. 205-209), et les programmes autres que `sshd` (l. 220).

### 4.3 Lire les fichiers sans rien perdre (`logs.py`, l. 77-101)

```python
occurrences: Counter[str] = Counter()  # rang de chaque ligne identique DANS ce fichier
for number, line in enumerate(lines, start=1):
    result.total_lines += 1
    raw = line.rstrip()
    if not raw:
        continue  # ligne vide : ignorée, sans anomalie
    occurrence = occurrences[raw]
    occurrences[raw] += 1
    event = parse_line(raw, str(path), number, occurrence, default_year, default_tz)
    if event is None:
        ...  # « Invalid user » (M5) → ignored_lines ; sinon → unrecognized (anomalie UNRECOGNIZED_LINE)
    elif event.event_id in seen:
        result.duplicates_ignored += 1
    else:
        seen.add(event.event_id)
        result.events.append(event)

result.events.sort(key=lambda e: (e.timestamp, e.source_file, e.line_number))
```

- Chaque ligne finit dans **un** compteur : événement, doublon, « Invalid user » ignorée, ou non reconnue.
  Rien n'est supprimé en silence (CDC F3).
- `errors="replace"` à la lecture (l. 73) : un octet illisible ne fait pas planter, la ligne devient « non reconnue ».
- **Tri final par date** : l'ordre du fichier n'a aucune influence (CDC §6 « Lignes SSH mélangées »).

### 4.4 Déduplication des événements (`logs.py`, l. 104-106)

```python
def event_id(raw_line: str, occurrence: int) -> str:
    return hashlib.sha256(f"{raw_line.rstrip()}#{occurrence}".encode("utf-8")).hexdigest()[:16]
```

- Même ligne, même rang → même identifiant, quel que soit le nom du fichier : relire le **même** journal
  (ou une copie renommée) ne crée pas d'événements en double.
- Deux lignes **identiques** dans **un même** fichier (deux échecs dans la même seconde) ont des rangs 0 et 1 →
  identifiants différents → **les deux sont gardées** (« sans disparition injustifiée », CDC §6).
- Limite assumée (README) : un journal n'a pas d'identifiant unique ; la méthode est documentée dans `docs/contracts.md` §8.

### 4.5 R1 — fenêtre glissante (`logs.py`, l. 141-164)

```python
window = timedelta(minutes=rule.window_minutes)
for ip, failures in _group(events, SshEventType.FAILURE, key=lambda e: e.ip).items():
    start = 0
    while start < len(failures):
        end = start
        while end + 1 < len(failures) and failures[end + 1].timestamp - failures[start].timestamp <= window:
            end += 1
        burst = failures[start:end + 1]
        if len(burst) >= rule.failure_threshold:
            alerts.append(Alert(
                alert_id=_alert_id("R1", ip, "", burst[0].event_id),
                rule="R1",
                timestamp=burst[rule.failure_threshold - 1].timestamp,  # moment où le seuil est atteint
                ...
            ))
            start = end + 1
        else:
            start += 1
```

- `_group` regroupe les **échecs** par IP, chacun **trié par date**.
- Pour chaque point de départ, on étend `end` tant que l'écart avec le **premier** échec est `<= window` :
  la borne est **incluse** (10 minutes pile = dans la fenêtre).
- Assez d'échecs → **une** alerte pour la rafale, puis on reprend **après** la rafale (pas d'alertes en cascade).
- La date de l'alerte est celle de l'échec qui **atteint** le seuil (`burst[N-1]`).

**Déroulé à la main (jeu inédit, N = 5, M = 10 min)**

| IP | Échecs | Fenêtre de 10 min la plus remplie | Alerte ? |
|---|---|---|---|
| `203.0.113.10` | 5 échecs entre 10:00:05 et 10:04:50 | 5 | **oui** (à **l'intérieur** de la fenêtre) |
| `198.51.100.7` | 10:00, 10:05, 10:12, 10:20, 10:31 | 2 (ex. 10:00–10:05) | **non** : 5 échecs au total, mais **à l'extérieur** d'une même fenêtre |

C'est exactement la démonstration demandée par le CDC §11. Tests : `test_t18a_exact_window_is_included`
(08:30:00 → 08:40:00, 10 min pile : alerte) et `test_t18b_window_exceeded_by_one_second` (08:40:01 : rien).

### 4.6 R2 — succès après échecs (`logs.py`, l. 171-190)

```python
failures = _group(events, SshEventType.FAILURE, key=lambda e: (e.user, e.ip))
for success in (e for e in events if e.event_type is SshEventType.SUCCESS):
    previous = [f for f in failures.get((success.user, success.ip), [])
                if success.timestamp - window <= f.timestamp <= success.timestamp]
    if len(previous) >= rule.failure_threshold:
        alerts.append(Alert(alert_id=_alert_id("R2", success.ip, success.user, success.event_id), ...))
```

- Clé de regroupement = **tuple** `(compte, IP)` : même compte **et** même IP (CDC F3).
- Pour chaque succès, on garde les échecs dans `[succès − M ; succès]`.
- Jeu inédit (N = 3) : `admin` depuis `192.0.2.50` → **alerte** ; `alice` depuis `192.0.2.60` (2 échecs puis succès à
  11:12) → **pas d'alerte** = le contre-exemple du CDC §11. Avec N = 2 dans le JSON, `alice` déclenche R2
  (vérifié pendant l'audit : 3 alertes au lieu de 2), **sans modifier le code**.

### 4.7 Pas de doublon à la 2e analyse (`incidents.py`, l. 67-80 et 189-193)

```python
def _same_alert(alert: Alert, known: Alert) -> bool:
    if alert.alert_id == known.alert_id:
        return True
    return (alert.rule == known.rule == "R1" and alert.ip == known.ip
            and bool(set(alert.event_ids) & set(known.event_ids)))
```

- `_alert_id` = empreinte de (règle, IP, compte, événement d'ancrage) → **mêmes données, même identifiant**.
- Pour R1, une rafale vue « autrement » (nouveaux échecs ajoutés) est reconnue grâce à l'**intersection**
  d'ensembles (`&`) des événements.
- Preuve : 2e `analyze` du jeu inédit → « nouvelles alertes enregistrées : 0 — total enregistré : 2 ».

## 5. Notions Python

Expressions régulières (`re.compile`, groupes nommés, `match`), `datetime` / `timedelta` / fuseaux,
`collections.Counter`, `hashlib.sha256`, tri avec `key=lambda` sur un tuple, boucles `while` à deux indices,
découpage de liste `failures[start:end + 1]`, générateurs `(e for e in …)`, ensembles et intersection `&`,
`ipaddress.ip_address`.

## 6. Commandes

```bash
python main.py analyze
python main.py --config donnees_inedites/config.json analyze      # 2 alertes ; relancer → 0 nouvelle
python -m unittest tests.test_logs -v
python -m unittest tests.test_logs.R1Test.test_t18a_exact_window_is_included -v
```

## 7. Tests à connaître

| Test | Type | Ce qu'il prouve |
|---|---|---|
| `R1Test.test_t16a_exact_threshold_triggers` | limite | seuil exact (5) → alerte |
| `R1Test.test_t17_threshold_minus_one_does_not_trigger` | limite | seuil − 1 (4) → rien |
| `R1Test.test_t18a_exact_window_is_included` / `test_t18b_window_exceeded_by_one_second` | limite | fenêtre inclusive à la seconde |
| `R1Test.test_t15_unordered_lines_give_the_same_alert` | limite | lignes mélangées → même alerte |
| `R1Test.test_t21_threshold_change` | nominal | seuil 5 / 3, fenêtre 1 min, règle désactivée |
| `R2Test.test_t19_success_after_failures` / `test_t20_failures_too_old_do_not_trigger` | nominal / limite | R2 et contre-exemple |
| `ParsingTest.test_t13_malformed_lines_are_counted`, `test_t14_empty_file` | erreur | lignes fausses, fichier vide |
| `DeduplicationTest.test_t22_same_file_read_twice`, `test_t22c_identical_lines_in_one_file_are_kept` | limite | déduplication sans perte |

**Test expliqué en détail (`test_t16a`)** : la fonction d'aide `line("08:0i:00")` fabrique une ligne syslog
d'échec pour `root` depuis `203.0.113.9` ; on écrit 5 lignes de 08:00 à 08:04 dans un fichier temporaire
(`setUp` / `tearDown`), on les analyse, on applique R1 avec `RULE` (5 échecs / 10 min) et on vérifie
`len(alerts) == 1`. Si l'on remplaçait `>=` par `>` à la ligne 150 de `logs.py`, ce test échouerait (expérience du support S3 §3).

## 8. Démonstration à préparer (2-3 min)

1. `python main.py --config donnees_inedites/config.json analyze` : 25 lignes, 21 événements, 4 non reconnues,
   top 3, alertes R1 (`203.0.113.10`) et R2 (`admin`).
2. Expliquer `198.51.100.7` (5 échecs **hors** fenêtre) et `alice` (contre-exemple R2).
3. Relancer → 0 nouvelle alerte.
4. Modifier `detection.r2.failure_threshold` de 3 à 2 dans `donnees_inedites/config.json`, relancer → `alice` apparaît.
   **Remettre 3 ensuite.**

## 9. Questions et exercices

- Questions : [`09-QUESTIONS-SOUTENANCE.md`](09-QUESTIONS-SOUTENANCE.md) §C.
- Exercices : [`10-EXERCICES-PRATIQUES.md`](10-EXERCICES-PRATIQUES.md) C1 à C3.

## 10. Check-list de C

- [ ] Je sais lire une regex de `logs.py` et dire ce que capture chaque groupe.
- [ ] Je sais expliquer les 4 destins possibles d'une ligne (événement, doublon, ignorée, non reconnue).
- [ ] Je sais dérouler R1 sur `203.0.113.10` et `198.51.100.7`, et R2 sur `admin` et `alice`.
- [ ] Je sais expliquer `<= window` (fenêtre inclusive) et `>= failure_threshold`.
- [ ] Je sais expliquer `event_id` et pourquoi deux lignes identiques sont gardées.
- [ ] Je sais changer un seuil en direct et le remettre.
- [ ] Je connais le parcours complet d'une donnée (fiche `06`).
