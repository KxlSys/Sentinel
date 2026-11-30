# Lot A — P1 INVENTORY

**Membre A** · branche `feature/inventory-cli` · également **responsable de l'intégration** (fichiers communs).

## Objectif

Charger, valider et afficher l'inventaire (CDC F1), avec un récapitulatif des anomalies, depuis le menu
(choix 1) et la commande `python main.py inventory [--environment production|test]`.

## Périmètre

| À faire | Référence |
|---|---|
| `load_inventory(path, default_timeout_seconds)` : JSON et CSV selon l'extension | `contracts.md` §2 |
| Validation IPv4 (`is_valid_ipv4`, module `ipaddress`) | CDC F1 |
| Validation des services (nom, port 1-65535, délai > 0, délai par défaut) | INT-08 |
| Identifiants dupliqués : 1re occurrence **valide** gardée | INT-06 |
| Rejet machine / service, codes `MISSING_FIELD`, `INVALID_IP`, `INVALID_ENVIRONMENT`, `DUPLICATE_ID`, `INVALID_SERVICE`, `NO_VALID_SERVICE`, `INCONSISTENT_ROWS` | `contracts.md` §2, §8.8 |
| `filter_by_environment` | CDC F1 |
| Zone A de `main.py` : `run_inventory` → tableau des machines (`format_table`), récapitulatif (`format_anomalies`), code 0 ; `InventoryError` → code 1 | INT-11, INT-12, INT-20 |
| Inventaire vide : message clair, bilan à zéro | CDC §6 |

Hors périmètre : supervision, journaux, incidents.

## Données

`data/inventory.json`, `data/inventory.csv` — résultats attendus : `formats-donnees.md` §3 (3 machines valides
dans chaque fichier). Fichiers de test supplémentaires : `tests/donnees/inventory/` ou fichiers temporaires.

## Tests à écrire (`tests/test_inventory.py`)

T01, T02, T03, T03b, T04, T05 (bornes 0, 1, 65535, 70000), T05b, T05c, T06, T07, T08, T31 (partie inventaire),
plus : BOM accepté, CSV aux lignes incohérentes, filtre par environnement, commande `inventory` (code 0 / 1).

## Crash Test

Cas 2 (fichier absent) et 4 (JSON invalide) pour l'inventaire ; cas 10 (saisie incorrecte) pour le menu.

## Points d'attention

- `True` n'est pas un port valide (`bool` est un `int` en Python) — voir `config._require_int`.
- Ne pas confondre machine **rejetée** et service rejeté : la machine reste si un service valide subsiste.
- En tant que responsable de l'intégration : traiter rapidement les issues « [CONTRAT] » des autres lots.
