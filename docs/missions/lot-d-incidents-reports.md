# Lot D — P4 INCIDENTS & REPORTS

**Membre D** · branche `feature/incidents-reports`

## Objectif

Gérer alertes et incidents avec persistance JSON (CDC F4, F5) et produire les rapports CSV, JSON et TXT,
depuis le menu (choix 4 et 5) et les commandes `python main.py incidents` et `python main.py report`.

## Périmètre

| À faire | Référence |
|---|---|
| `write_json_atomic` : fichier temporaire dans le même dossier, `flush` + `os.fsync`, `os.replace` ; nettoyage en cas d'erreur | `contracts.md` §8.7, INT-17 |
| `load_*` / `save_*` : fichier absent → liste vide ; JSON corrompu → `PersistenceError`, fichier **jamais écrasé** ; format `{"version": 1, ...}` ; lecture `utf-8-sig` | `contracts.md` §5 |
| `merge_alerts` : rapprochement par clé propre à la règle (R1 : IP + recouvrement ; R2 : IP + compte + succès) | `contracts.md` §8.5, INT-15 |
| Incidents : `create_incident`, `create_incident_from_alert` (un seul par alerte), `get_incident`, `change_status` (table `ALLOWED_TRANSITIONS`), historique, `created_at` / `updated_at` | CDC F4, `contracts.md` §8.6 |
| Identifiants `INC-0001`… jamais réutilisés ; identifiant inexistant → `IncidentNotFoundError`, aucune création implicite | CDC §6 |
| Exports : `export_supervision_csv`, `export_alerts_incidents_json`, `build_text_summary`, `export_text_summary` (UTF-8 explicite) | CDC F5, `contracts.md` §6 |
| Zones D de `main.py` : `run_incidents` (lister, ouvrir, convertir une alerte, changer le statut — saisies validées), `run_report` (exports + résumé console) | INT-11, INT-12 |

Tester avec des `Alert(...)`, `Incident(...)` et `SupervisionReport(...)` construits dans les tests :
aucune dépendance au code des Lots B et C pour avancer.

## Tests à écrire (`tests/test_incidents.py`, `tests/test_rapports.py`)

T22 à T22h (partie `merge_alerts`), T23, T24, T25, T26, T27 (redémarrage), T27b (fichier corrompu non écrasé),
T28 (deux lancements, pas de doublon), T29, T30 (CSV, JSON, TXT valides ; résumé avec sections vides).
Ajouter : écriture atomique interrompue (l'ancien fichier reste intact), nombre d'incidents ouverts dans le résumé
(question de soutenance Q8).

## Crash Test

Cas 5 (ID inexistant), 7 (analyse répétée, partie incidents), 8 (redémarrage), 9 (rapport cohérent).

## Livrable associé

Rapports exemples **générés par le logiciel** dans `docs/exemples/` lors de la qualification finale
(procédure dans `docs/exemples/README.md`) — jamais écrits à la main.
