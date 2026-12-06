# Membre B - supervision simulée

**Responsabilité officielle :** scénarios de simulation, statuts `UP`, `DOWN` et `ERROR`, disponibilité des services, résultats par machine et globaux, principe des contrôles TCP. Le contrôle TCP réel est facultatif et **n'est pas implémenté** dans Sentinel.

> Pré-requis : lire `ASSR-Sentinel-Guide-Commun.md`. Ce dossier prépare la partie B sans avoir besoin d'ouvrir un autre dossier individuel.

## 1. Périmètre à présenter

Le membre B explique que Sentinel ne contacte aucun hôte. Les résultats sont lus dans un fichier JSON de scénario. Le code associe ensuite un statut à chaque service valide de l'inventaire, choisit le résultat le plus pertinent et calcule des bilans.

## 2. Fichiers Python concernés

| Fichier | Rôle |
|---|---|
| `src/supervision.py` | lecture du scénario, association et choix des statuts |
| `src/models.py` | `ServiceStatus`, `SupervisionResult`, `StatusCounts`, `SupervisionReport` |
| `src/commandes.py` | `_supervise`, `run_supervision` et affichage du bilan |
| `src/config.py` | mode de supervision autorisé et chemin du scénario |
| `tests/test_supervision.py` | règles et cas limites de simulation |

Les données sont `data/scenarios.json` et `donnees_inedites/scenarios.json`.

## 3. Fonctions à maîtriser

| Fonction ou constante | Rôle |
|---|---|
| `load_scenarios` | lit le JSON et garde les entrées valides |
| `_parse_entry` | transforme une entrée JSON en `SupervisionResult` |
| `run_simulation` | associe les résultats aux services de l'inventaire |
| `_choose` | choisit le plus récent, puis le plus défavorable en cas d'égalité |
| `STATUS_SEVERITY` | définit `ERROR > DOWN > UP` pour départager |
| `_count`, `StatusCounts.availability_rate` | comptent les états et calculent la disponibilité |
| `commandes._supervise` | assemble inventaire, scénario et rapport |

## 4. Extraits du code réel et explications simples

### Seul le scénario est accepté - `src/config.py`

```python
#: Modes de supervision acceptés. Seul le mode simulation est prévu pour le
#: socle obligatoire ; un mode « tcp » éventuel sera ajouté plus tard.
SUPPORTED_SUPERVISION_MODES = ("simulation",)
```

Cette constante est la preuve courte et vérifiable que Sentinel n'implémente pas de connexion TCP réelle. Le projet simule un résultat à partir d'un fichier local, ce qui rend la démonstration reproductible et sans réseau.

### Lecture tolérante du scénario - `src/supervision.py`

```python
results, anomalies = [], []
for number, entry in enumerate(data["results"], start=1):
    try:
        results.append(_parse_entry(entry, default_tz))
    except ValueError as exc:
        anomalies.append(Anomaly(path.name, f"résultat #{number}", str(exc), "INVALID_SCENARIO"))
return results, anomalies
```

Une entrée incorrecte ne met pas fin à toute la supervision. Elle devient une anomalie `INVALID_SCENARIO`. Les autres entrées exploitables continuent d'être utilisées.

### Un résultat par service attendu - `src/supervision.py`

```python
for machine in machines:
    counts = report.per_machine.setdefault(machine.machine_id, StatusCounts())
    for service in machine.services:
        candidates = by_target.get((machine.machine_id, service.port), [])
        if not candidates:
            chosen = SupervisionResult(machine.machine_id, service.port, None, ServiceStatus.ERROR,
                                       service.name, "aucun résultat dans le scénario")
            report.anomalies.append(Anomaly(
                "scénario", f"{machine.machine_id}:{service.port}",
                "aucun résultat pour ce service : statut ERROR", "MISSING_SCENARIO"))
        else:
            chosen = _choose(candidates, report.anomalies)
            chosen = SupervisionResult(chosen.machine_id, chosen.port, chosen.timestamp, chosen.status,
                                       service.name, chosen.detail)
        report.results.append(chosen)
        _count(counts, chosen.status)
        _count(report.overall, chosen.status)
```

On parcourt d'abord l'inventaire, pas seulement le scénario. Un service absent du scénario ne disparaît donc jamais : il devient `ERROR` et une anomalie le documente.

### Le départage des résultats contradictoires - `src/supervision.py`

```python
latest_time = max(result.timestamp for result in candidates)
latest = [result for result in candidates if result.timestamp == latest_time]
chosen = max(latest, key=lambda result: STATUS_SEVERITY[result.status])
if len({result.status for result in latest}) > 1:
    anomalies.append(Anomaly(
        "scénario", f"{chosen.machine_id}:{chosen.port}",
        f"résultats contradictoires à {latest_time.isoformat()} : {chosen.status.value} retenu",
        "CONFLICTING_RESULTS"))
return chosen
```

Le code sélectionne d'abord la date la plus récente. Si deux résultats ont exactement cette date, il retient le plus grave selon `STATUS_SEVERITY`. Le conflit reste visible dans les anomalies : il n'est pas masqué.

## 5. Notions Python à maîtriser

- `Enum` / `StrEnum` : un statut a une liste de valeurs contrôlée.
- dictionnaire dont la clé est un tuple : ici `(machine_id, port)`.
- `setdefault` : créer un compteur de machine seulement s'il n'existe pas.
- `max(..., key=...)` : choisir un objet selon une règle explicite.
- `datetime` et fuseau horaire : comparer des dates non ambiguës.
- valeur `None` : disponibilité non calculable si aucun service n'existe.

## 6. Parcours des données

```text
data/scenarios.json -> load_scenarios -> SupervisionResult + anomalies
inventaire validé -----> run_simulation -> résultats par service
                                       -> compteurs par machine et global
                                       -> SupervisionReport -> CLI / CSV
```

La disponibilité est `nombre de services UP / nombre total de services`. Si le total vaut zéro, la valeur renvoyée est `None` et l'affichage utilise `n/a` : aucune division par zéro.

## 7. Tests automatisés à présenter

```powershell
python -m unittest tests.test_supervision -v
python -m unittest tests.test_supervision.RulesTest.test_t11b_same_time_contradictory_results_keep_the_worst -v
python -m unittest tests.test_supervision.RulesTest.test_t11_service_without_scenario_is_error -v
python -m unittest tests.test_supervision.RulesTest.test_empty_inventory_has_no_division_by_zero -v
```

Le deuxième test est particulièrement utile à l'oral : il relie la table de sévérité à un résultat observable. Le troisième vérifie que l'absence de scénario produit bien `ERROR`, pas une disparition du service.

## 8. Questions possibles du professeur

1. Sentinel contacte-t-il vraiment les serveurs ?
2. Que faudrait-il ajouter pour un contrôle TCP réel et que prouverait-il exactement ?
3. Pourquoi utiliser un fichier de scénario plutôt qu'un statut écrit dans le code ?
4. Que se passe-t-il avec deux résultats au même horaire ?
5. Pourquoi un service sans scénario vaut-il `ERROR` ?
6. Comment se calcule la disponibilité et que vaut-elle si aucun service n'existe ?
7. Qu'est-ce qu'une cible `UNKNOWN_TARGET` ?
8. Pourquoi appliquer le fuseau par défaut à une date sans fuseau ?

Les réponses développées sont dans `ASSR-Sentinel-Questions-Soutenance.md`.

## 9. Exercices pratiques à faire avant les corrections

- B1 : pour trois résultats contradictoires, choisir celui retenu et l'anomalie attendue.
- B2 : calculer la disponibilité d'un rapport contenant 3 `UP`, 2 `DOWN`, 2 `ERROR`.
- B3 : expliquer pourquoi un scénario invalide ne doit pas annuler les résultats valides.
- B4 : lancer le jeu inédit et retrouver la disponibilité affichée.

Les énoncés complets et les données sont dans `ASSR-Sentinel-Exercices.md`.

## 10. Partie individuelle de la démonstration - 2 minutes

| Élément | Contenu |
|---|---|
| Ce que je présente | simulation locale, association inventaire/scénario, bilan global |
| Commande | `python main.py --no-color supervision` |
| Fichier à montrer | `src/supervision.py` |
| Fonction à expliquer | `run_simulation` et `_choose` |
| Résultat attendu | une ligne par service, bilan par machine et disponibilité globale |
| Test à présenter | `RulesTest.test_t11b_same_time_contradictory_results_keep_the_worst` |
| Question de relance | « Pourquoi pas de socket ou de ping dans cette version ? » |

Dire explicitement : « Le TCP réel est facultatif et non implémenté. Cette version est une simulation locale reproductible. »

## 11. Checklist de compréhension

- [ ] Je n'affirme jamais que Sentinel réalise un contrôle TCP réel.
- [ ] Je sais expliquer la clé `(machine_id, port)` et le choix du statut.
- [ ] Je peux calculer une disponibilité et expliquer `n/a`.
- [ ] Je sais lancer la commande et le test de conflit.
- [ ] Je sais localiser les résultats par service, par machine et globaux.
- [ ] J'ai lu les responsabilités A, C et D pour relier la supervision aux autres modules.
