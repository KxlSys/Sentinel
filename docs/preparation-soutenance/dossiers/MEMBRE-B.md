# Dossier du membre B — Supervision et simulation

| À étudier | Où |
|---|---|
| **Fiche principale** | [`../03-MEMBRE-B-SUPERVISION.md`](../03-MEMBRE-B-SUPERVISION.md) (commencer par le §0 : **pas de contrôle TCP réel**) |
| Fichiers Python | `src/supervision.py`, `src/models.py` (`ServiceStatus`, `SupervisionResult`, `StatusCounts`, `SupervisionReport`), `src/commandes.py` (`run_supervision`, `_supervise`) |
| Données | `data/scenarios.json`, `donnees_inedites/scenarios.json` |
| Questions | [`../09-QUESTIONS-SOUTENANCE.md`](../09-QUESTIONS-SOUTENANCE.md), partie **B** (B1 à B10) + questions communes |
| Exercices (sans correction) | [`../10-EXERCICES-PRATIQUES.md`](../10-EXERCICES-PRATIQUES.md), **B1 à B3** + E3, E4 |
| Corrections (après avoir cherché) | [`../11-CORRECTIONS-EXERCICES.md`](../11-CORRECTIONS-EXERCICES.md), B1 à B3 |
| Sa partie de la démonstration | [`../12-SCENARIO-DEMONSTRATION.md`](../12-SCENARIO-DEMONSTRATION.md), **étape 2** (2 min) |
| Son temps de parole | [`../13-REPARTITION-SOUTENANCE.md`](../13-REPARTITION-SOUTENANCE.md) §2 : son module sur la diapo 2, moitié « supervision » de la diapo 3, démo étape 2, bilan (limites) |

## Fonctions essentielles

`load_scenarios`, `_parse_entry`, `run_simulation`, `_choose`, `_count`, `STATUS_SEVERITY` (supervision) ·
`StatusCounts.total`, `StatusCounts.availability_rate` (models).

## Tests à maîtriser

```bash
python -m unittest tests.test_supervision -v
python -m unittest tests.test_supervision.RulesTest.test_t11b_same_time_contradictory_results_keep_the_worst -v
python -m unittest tests.test_supervision.RulesTest.test_t11_service_without_scenario_is_error -v
python -m unittest tests.test_supervision.RulesTest.test_empty_inventory_has_no_division_by_zero -v
```

## Checklist

- [ ] Savoir dire : « la supervision est simulée ; le TCP réel est facultatif et non réalisé »
- [ ] Recalculer 43 % (jeu inédit) et 57 % (démonstration) à la main
- [ ] Exercices B1-B3 faits (B3 uniquement dans `demo_assr/`, sur `127.0.0.1`)
- [ ] Démo étape 2 répétée deux fois
- [ ] Questions B1-B10 + communes travaillées
- [ ] Entrée personnelle du journal d'équipe rédigée
