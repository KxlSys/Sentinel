# Lot B — P2 SUPERVISION

**Membre B** · branche `feature/supervision`

## Objectif

Associer chaque service de l'inventaire à un résultat simulé (CDC F2) et produire un bilan par machine
et global, depuis le menu (choix 2) et la commande `python main.py supervision`.
**Aucune connexion réseau réelle** (pas de `socket` dans ce lot).

## Périmètre

| À faire | Référence |
|---|---|
| `load_scenarios(path)` : lecture de `scenarios.json`, `ScenarioError` si fichier absent / JSON invalide / racine incorrecte | `contracts.md` §3 |
| Statuts UP / DOWN / ERROR ; entrée invalide → `INVALID_SCENARIO` | `formats-donnees.md` §4 |
| Résultat le plus récent par (machine, port) | INT-03 |
| Ex aequo contradictoires → ERROR > DOWN > UP + `CONFLICTING_RESULTS` | INT-04 |
| Service sans scénario → ERROR + `MISSING_SCENARIO` ; cible hors inventaire → `UNKNOWN_TARGET` | INT-05 |
| `run_simulation` → `SupervisionReport` : `per_machine`, `overall` (`StatusCounts`) | CDC F2 |
| Zone B de `main.py` : `run_supervision` → tableau (machine, service, port, statut coloré via `format_status`), bilan, anomalies | INT-18, INT-20 |

Pour la commande, l'inventaire est chargé avec `inventory.load_inventory` (Lot A). En attendant sa fusion,
tester `run_simulation` avec des `Machine(...)` construites dans les tests.

## Données

`data/scenarios.json` : `srv-test-01:8080` (le DOWN récent l'emporte), `srv-inconnu-99` (hors inventaire),
`MAYBE` (statut invalide), `srv-web-01:443` DOWN, `srv-db-01:5432` ERROR.

## Tests à écrire (`tests/test_supervision.py`)

T09, T10, T11, T11b (plus récent ; ex aequo), inventaire vide (taux `None`, pas de division par zéro),
scénario remplacé par un autre fichier sans changer le code, fichier absent, JSON invalide, BOM accepté.

## Crash Test

Cas 2 et 4 pour le fichier de scénarios ; cas 9 (cohérence des chiffres du bilan avec les résultats).
