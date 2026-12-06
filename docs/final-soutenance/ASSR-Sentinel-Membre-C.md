# Membre C - journaux SSH et détection

**Responsabilité officielle :** parsing des journaux SSH, extraction des événements, statistiques, fenêtres temporelles, règles R1 et R2, déduplication des alertes.

> Pré-requis : lire `ASSR-Sentinel-Guide-Commun.md`. Ce dossier est autonome pour préparer la partie C.

## 1. Périmètre à présenter

Le membre C explique comment une ligne de journal texte devient un événement SSH typé, puis une alerte. Sentinel reconnaît des formats syslog et ISO 8601, traite les échecs et réussites SSH, ignore les lignes inutilisables sans planter et applique deux règles temporelles configurables.

- **R1** : au moins N échecs depuis une même IP dans une fenêtre de M minutes.
- **R2** : une connexion réussie précédée d'au moins N échecs pour le même compte et la même IP dans M minutes.

## 2. Fichiers Python concernés

| Fichier | Rôle |
|---|---|
| `src/logs.py` | parsing, statistiques, R1, R2, identifiants d'événements et alertes |
| `src/models.py` | `SshEvent`, `Alert`, `RuleConfig`, `LogParseResult`, `FailureStats` |
| `src/config.py` | seuils, fenêtres, sévérité, année et fuseau |
| `src/incidents.py` | déduplication persistante par `merge_alerts` |
| `src/commandes.py` | `run_analyze` et affichage |
| `tests/test_logs.py` | jeux de tests des formats, limites et règles |

Les journaux de travail sont `data/ssh.log`, `donnees_inedites/auth.log` et `donnees_inedites/vide.log`.

## 3. Fonctions à maîtriser

| Fonction | Rôle |
|---|---|
| `parse_line`, `_split` | reconnaître une ligne et créer un `SshEvent` |
| `parse_files`, `event_id` | lire, dédupliquer et trier les événements |
| `compute_failure_stats`, `top_failing_ips` | produire les statistiques utiles |
| `detect_r1`, `detect_r2` | appliquer les règles sur des fenêtres inclusives |
| `_group`, `_alert_id` | regrouper les événements et fabriquer un identifiant stable |
| `incidents.merge_alerts`, `_same_alert` | ne pas sauvegarder deux fois la même alerte |

## 4. Extraits du code réel et explications simples

### Reconnaître une ligne SSH - `src/logs.py`

```python
def parse_line(line: str, source_file: str, line_number: int, occurrence: int,
               default_year: int, default_tz: tzinfo) -> SshEvent | None:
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

`_split` sépare l'horodatage du message et vérifie qu'il s'agit de `sshd`. Ensuite, chaque expression régulière cherche une forme de message connue. Le résultat est soit un objet `SshEvent`, soit `None` : une ligne inconnue n'est jamais forcée dans un faux événement.

### Continuer malgré une ligne non reconnue - `src/logs.py`

```python
for number, line in enumerate(lines, start=1):
    result.total_lines += 1
    raw = line.rstrip()
    if not raw:
        continue
    occurrence = occurrences[raw]
    occurrences[raw] += 1
    event = parse_line(raw, str(path), number, occurrence, default_year, default_tz)
    if event is None:
        parts = _split(raw, default_year, default_tz)
        if parts is not None and INVALID_USER.match(parts[1]):
            result.ignored_lines += 1
        else:
            result.unrecognized.append(Anomaly(path.name, f"ligne {number}", f"ligne non reconnue : {raw[:80]}",
                                               "UNRECOGNIZED_LINE"))
    elif event.event_id in seen:
        result.duplicates_ignored += 1
    else:
        seen.add(event.event_id)
        result.events.append(event)
```

Chaque ligne a un traitement clair : vide, ignorée, anomalie, doublon ou événement conservé. Le compteur `occurrence` distingue deux lignes identiques placées à des rangs différents dans un même fichier. Après lecture, les événements sont triés par date : l'ordre brut d'un fichier n'est pas une hypothèse du détecteur.

### Règle R1 : fenêtre inclusive - `src/logs.py`

```python
window = timedelta(minutes=rule.window_minutes)
alerts = []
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
                timestamp=burst[rule.failure_threshold - 1].timestamp,
                ip=ip,
                severity=rule.severity,
                event_ids=tuple(e.event_id for e in burst),
            ))
            start = end + 1
        else:
            start += 1
```

`timedelta` représente la durée M minutes. La comparaison `<= window` rend les bornes inclusives : un événement à exactement M minutes est inclus. L'alerte est horodatée au moment où le seuil N est atteint, pas à la fin arbitraire du fichier.

### Règle R2 : même compte et même IP - `src/logs.py`

```python
failures = _group(events, SshEventType.FAILURE, key=lambda e: (e.user, e.ip))
alerts = []
for success in (e for e in events if e.event_type is SshEventType.SUCCESS):
    previous = [f for f in failures.get((success.user, success.ip), [])
                if success.timestamp - window <= f.timestamp <= success.timestamp]
    if len(previous) >= rule.failure_threshold:
        alerts.append(Alert(
            alert_id=_alert_id("R2", success.ip, success.user, success.event_id),
            rule="R2",
            timestamp=success.timestamp,
            ip=success.ip,
            severity=rule.severity,
            event_ids=tuple(f.event_id for f in previous) + (success.event_id,),
            user=success.user,
        ))
```

R2 ne mélange pas les comptes ni les adresses IP : la clé est le tuple `(user, ip)`. La compréhension de liste conserve seulement les échecs situés dans la fenêtre avant la réussite courante. La réussite devient l'ancre de l'identifiant d'alerte.

## 5. Notions Python à maîtriser

- expressions régulières (`re.compile`, `match`) : reconnaître un format, pas deviner un texte.
- `datetime` et `timedelta` : comparer les heures et les fenêtres.
- `Counter`, dictionnaires et tuples : compter et regrouper avec une clé métier.
- générateurs et compréhensions de liste : parcourir une sélection d'événements.
- hachage SHA-256 : produire un identifiant stable ; ce n'est pas du chiffrement des données.
- `set` : mémoriser les identifiants déjà vus pour ignorer les doublons.

## 6. Parcours des données

```text
fichier ssh.log -> parse_line -> SshEvent ou Anomaly
                    -> parse_files -> événements dédupliqués, triés
                    -> statistiques + detect_r1 / detect_r2 -> Alert
                    -> merge_alerts -> sauvegarde JSON -> incidents éventuels
```

Les seuils et fenêtres ne sont pas écrits dans le code de détection : ils viennent de `config.json` via `RuleConfig`. Cela permet de tester un jeu de données inédit avec une configuration distincte, sans modifier `src/logs.py`.

## 7. Tests automatisés à présenter

```powershell
python -m unittest tests.test_logs -v
python -m unittest tests.test_logs.R1Test.test_t16a_exact_threshold_triggers -v
python -m unittest tests.test_logs.R1Test.test_t18a_exact_window_is_included -v
python -m unittest tests.test_logs.R1Test.test_t18b_window_exceeded_by_one_second -v
python -m unittest tests.test_logs.R2Test.test_t20_failures_too_old_do_not_trigger -v
```

Présenter ensemble les deux tests de fenêtre : exactement à la limite doit déclencher ; une seconde de plus ne doit pas déclencher. C'est la meilleure preuve que la condition `<=` est comprise.

## 8. Questions possibles du professeur

1. Quelles formes de ligne Sentinel reconnaît-il ?
2. Que se passe-t-il avec une ligne invalide ou encodée imparfaitement ?
3. Pourquoi trier les événements après lecture ?
4. Quelle est la différence métier entre R1 et R2 ?
5. Les bornes des fenêtres sont-elles inclusives ?
6. Pourquoi R2 utilise-t-elle `(user, ip)` plutôt que seulement une IP ?
7. Comment le projet évite-t-il les alertes dupliquées ?
8. À quoi sert un identifiant obtenu par hash ?

Les réponses développées sont dans `ASSR-Sentinel-Questions-Soutenance.md`.

## 9. Exercices pratiques à faire avant les corrections

- C1 : classer des lignes comme événement, ligne ignorée ou anomalie.
- C2 : dessiner une fenêtre R1 et décider si la limite exacte compte.
- C3 : déterminer si une réussite déclenche R2 avec deux comptes différents.
- C4 : expliquer la différence entre un doublon d'événement et une alerte déjà connue.

Les énoncés complets sont dans `ASSR-Sentinel-Exercices.md`.

## 10. Partie individuelle de la démonstration - 2 minutes

| Élément | Contenu |
|---|---|
| Ce que je présente | analyse locale, anomalies, alertes R1/R2 et seuils de configuration |
| Commande | `python main.py --no-color analyze` |
| Fichier à montrer | `src/logs.py` |
| Fonction à expliquer | `detect_r1` puis une comparaison de fenêtre `<= window` |
| Résultat attendu | événements SSH, statistiques et alertes affichés/sauvegardés |
| Test à présenter | `R1Test.test_t18a_exact_window_is_included` |
| Question de relance | « Pourquoi une ligne incorrecte ne bloque-t-elle pas l'analyse ? » |

Pendant la démo, ne modifier ni le code ni le dépôt. Si le professeur veut varier un seuil, utiliser une copie temporaire de la configuration, exécuter la commande, puis supprimer cette copie.

## 11. Checklist de compréhension

- [ ] Je peux distinguer R1 de R2 sans lire mes notes.
- [ ] Je sais expliquer les fenêtres inclusives et le test de la seconde supplémentaire.
- [ ] Je sais dire ce que deviennent ligne inconnue, ligne ignorée et doublon.
- [ ] Je comprends la clé `(user, ip)` de R2 et l'intérêt du hash.
- [ ] Je sais lancer la commande et un test de limite hors ligne.
- [ ] J'ai lu les responsabilités A, B et D pour relier la détection au projet complet.
