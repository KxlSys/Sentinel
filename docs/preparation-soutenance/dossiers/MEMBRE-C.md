# Dossier du membre C — Journaux SSH et règles R1/R2

| À étudier | Où |
|---|---|
| **Fiche principale** | [`../04-MEMBRE-C-JOURNAUX-DETECTION.md`](../04-MEMBRE-C-JOURNAUX-DETECTION.md) |
| Fichiers Python | `src/logs.py`, `src/models.py` (`SshEvent`, `LogParseResult`, `RuleConfig`, `Alert`), `src/commandes.py` (`run_analyze`), `src/incidents.py` (`merge_alerts`, `_same_alert`) |
| Données | `data/ssh.log`, `donnees_inedites/auth.log`, `donnees_inedites/vide.log` ; formats : `docs/formats-donnees.md` §5 ; déduplication : `docs/contracts.md` §8 |
| Questions | [`../09-QUESTIONS-SOUTENANCE.md`](../09-QUESTIONS-SOUTENANCE.md), partie **C** (C1 à C10) + questions communes |
| Exercices (sans correction) | [`../10-EXERCICES-PRATIQUES.md`](../10-EXERCICES-PRATIQUES.md), **C1 à C3** + E1, E2 |
| Corrections (après avoir cherché) | [`../11-CORRECTIONS-EXERCICES.md`](../11-CORRECTIONS-EXERCICES.md), C1 à C3, E1, E2 |
| Sa partie de la démonstration | [`../12-SCENARIO-DEMONSTRATION.md`](../12-SCENARIO-DEMONSTRATION.md), **étape 3** (2 min 30, avec changement de seuil) |
| Son temps de parole | [`../13-REPARTITION-SOUTENANCE.md`](../13-REPARTITION-SOUTENANCE.md) §2 : son module sur la diapo 2, diapo 4, démo étape 3, bilan (anomalie et test) |

## Fonctions essentielles

`parse_line`, `_split`, `parse_files`, `event_id`, `compute_failure_stats`, `top_failing_ips`, `detect_r1`,
`detect_r2`, `_group`, `_alert_id` (logs) · `merge_alerts`, `_same_alert` (incidents).

## Tests à maîtriser

```bash
python -m unittest tests.test_logs -v
python -m unittest tests.test_logs.R1Test.test_t16a_exact_threshold_triggers -v
python -m unittest tests.test_logs.R1Test.test_t18a_exact_window_is_included -v
python -m unittest tests.test_logs.R1Test.test_t18b_window_exceeded_by_one_second -v
python -m unittest tests.test_logs.R2Test.test_t20_failures_too_old_do_not_trigger -v
```

## Checklist

- [ ] Dérouler R1 (`203.0.113.10` / `198.51.100.7`) et R2 (`admin` / `alice`) sur papier
- [ ] Changer le seuil R2 en direct, puis `git restore donnees_inedites/config.json`
- [ ] Exercices C1-C3, E1, E2 faits sans correction
- [ ] Démo étape 3 répétée deux fois
- [ ] Questions C1-C10 + communes travaillées
- [ ] Entrée personnelle du journal d'équipe rédigée
