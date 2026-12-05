# Dossier du membre D — Incidents, persistance et rapports

| À étudier | Où |
|---|---|
| **Fiche principale** | [`../05-MEMBRE-D-INCIDENTS-RAPPORTS.md`](../05-MEMBRE-D-INCIDENTS-RAPPORTS.md) |
| Fichiers Python | `src/incidents.py`, `src/rapports.py`, `src/models.py` (`IncidentStatus`, `ALLOWED_TRANSITIONS`, `StatusChange`, `Incident`, `Alert`), `src/commandes.py` (`run_incidents`, `_convert`, `_change`, `run_report`) |
| Données | `out/` (produit à l'exécution), `docs/exemples/` (rapports exemples versionnés) |
| Questions | [`../09-QUESTIONS-SOUTENANCE.md`](../09-QUESTIONS-SOUTENANCE.md), partie **D** (D1 à D10) + questions communes |
| Exercices (sans correction) | [`../10-EXERCICES-PRATIQUES.md`](../10-EXERCICES-PRATIQUES.md), **D1 à D3** + E3, E4 |
| Corrections (après avoir cherché) | [`../11-CORRECTIONS-EXERCICES.md`](../11-CORRECTIONS-EXERCICES.md), D1 à D3 |
| Sa partie de la démonstration | [`../12-SCENARIO-DEMONSTRATION.md`](../12-SCENARIO-DEMONSTRATION.md), **étape 4** (2 min 30 : incident, redémarrage, rapports) |
| Son temps de parole | [`../13-REPARTITION-SOUTENANCE.md`](../13-REPARTITION-SOUTENANCE.md) §2 : son module sur la diapo 2, diapo 5, démo étape 4, bilan (IA) |

## Fonctions essentielles

`write_json_atomic`, `load_incidents`, `save_incidents`, `load_alerts`, `save_alerts`, `merge_alerts`,
`create_incident`, `create_incident_from_alert`, `get_incident`, `change_status`, `alert_to_dict`,
`incident_to_dict`, `incident_from_dict`, `_load_list` (incidents) · `export_supervision_csv`,
`export_alerts_incidents_json`, `build_text_summary`, `export_text_summary` (rapports).

## Tests à maîtriser

```bash
python -m unittest tests.test_incidents tests.test_rapports -v
python -m unittest tests.test_incidents.IncidentLifecycleTest.test_t25_forbidden_transitions_leave_incident_unchanged -v
python -m unittest tests.test_incidents.PersistenceTest.test_t27_incidents_survive_a_restart -v
python -m unittest tests.test_incidents.PersistenceTest.test_failed_write_keeps_old_file_and_leaves_no_temp_file -v
python -m unittest tests.test_cli.EndToEndTest.test_incident_workflow_survives_restart -v
```

## Checklist

- [ ] Expliquer `ALLOWED_TRANSITIONS` et `change_status` ligne par ligne
- [ ] Expliquer l'écriture atomique (`tempfile` + `os.replace`)
- [ ] Rejouer le redémarrage (incident retrouvé avec son historique)
- [ ] Exercices D1-D3 faits sans correction
- [ ] Démo étape 4 répétée deux fois
- [ ] Questions D1-D10 + communes travaillées
- [ ] Entrée personnelle du journal d'équipe rédigée
