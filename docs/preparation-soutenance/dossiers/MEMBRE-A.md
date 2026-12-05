# Dossier du membre A — Inventaire, validation, configuration et CLI

| À étudier | Où |
|---|---|
| **Fiche principale** | [`../02-MEMBRE-A-INVENTAIRE-CLI.md`](../02-MEMBRE-A-INVENTAIRE-CLI.md) |
| Fichiers Python | `src/inventory.py`, `src/config.py`, `main.py`, `src/commandes.py` (couche CLI), `src/affichage.py` |
| Données | `data/inventory.json`, `data/inventory.csv`, `config.json`, `donnees_inedites/inventaire.csv`, `donnees_inedites/config.json` |
| Questions | [`../09-QUESTIONS-SOUTENANCE.md`](../09-QUESTIONS-SOUTENANCE.md), partie **A** (A1 à A10) + questions communes |
| Exercices (sans correction) | [`../10-EXERCICES-PRATIQUES.md`](../10-EXERCICES-PRATIQUES.md), **A1 à A3** + E2, E4 |
| Corrections (après avoir cherché) | [`../11-CORRECTIONS-EXERCICES.md`](../11-CORRECTIONS-EXERCICES.md), A1 à A3 |
| Sa partie de la démonstration | [`../12-SCENARIO-DEMONSTRATION.md`](../12-SCENARIO-DEMONSTRATION.md), **étape 1** (2 min) |
| Son temps de parole | [`../13-REPARTITION-SOUTENANCE.md`](../13-REPARTITION-SOUTENANCE.md) §2 : diapo 1, son module sur la diapo 2, démo étape 1, bilan |

## Fonctions essentielles

`load_inventory`, `_records_from_json`, `_records_from_csv`, `_validate`, `_parse_service`, `_to_int`,
`is_valid_ipv4`, `filter_by_environment` (inventory) · `load_config`, `parse_config`, `parse_timezone`,
`_require_int`, `_resolve_path`, `_parse_rule` (config) · `build_parser`, `run_menu`, `run_feature`, `main`
(main.py) · `run_inventory`, `RunOptions` (commandes).

## Tests à maîtriser

```bash
python -m unittest tests.test_inventory -v
python -m unittest tests.test_config -v
python -m unittest tests.test_inventory.ValidationTest.test_t03b_invalid_first_occurrence_does_not_block_the_id -v
python -m unittest tests.test_inventory.ValidationTest.test_t05_port_bounds -v
python -m unittest tests.test_cli.ConfigErrorsTest.test_missing_config_gives_clear_error_and_exit_1 -v
```

## Checklist

- [ ] Fiche 02 lue **avec le code ouvert**
- [ ] Les 5 tests ci-dessus lancés et expliqués à voix haute
- [ ] Exercices A1-A3 faits sans correction
- [ ] Démo étape 1 répétée deux fois
- [ ] Questions A1-A10 + communes travaillées
- [ ] Entrée personnelle du journal d'équipe rédigée
