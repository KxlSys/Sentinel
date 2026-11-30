# Développement parallèle — règles d'intégration

> **Mise à jour du 30/11/2026.** L'application a finalement été implémentée d'un seul tenant sur la branche
> `feature/core` (simplification décidée par l'équipe). Les « zones » de `main.py` n'existent plus : les
> traitements sont dans `src/commandes.py`. Ces fiches servent désormais de **guide de relecture** :
> chaque membre s'approprie le module de son lot, ses tests et ses cas du Crash Test, pour pouvoir les
> expliquer à la soutenance.

> **Ne pas démarrer** avant la fusion autorisée de la PR #1 (fondations) dans `main`.
> Les quatre lots partent ensuite **du même commit de `main`**.

| Lot | Phase | Membre | Branche | Fiche |
|---|---|---|---|---|
| A | P1 — Inventory | A (responsable de l'intégration) | `feature/inventory-cli` | [`lot-a-inventory.md`](lot-a-inventory.md) |
| B | P2 — Supervision | B | `feature/supervision` | [`lot-b-supervision.md`](lot-b-supervision.md) |
| C | P3 — Detection | C | `feature/ssh-detection` | [`lot-c-detection.md`](lot-c-detection.md) |
| D | P4 — Incidents & reports | D | `feature/incidents-reports` | [`lot-d-incidents-reports.md`](lot-d-incidents-reports.md) |

## 1. Démarrage (chaque membre, avec son propre compte)

```bash
git switch main
git pull
git switch -c feature/<lot>
git push -u origin feature/<lot>
```

Ouvrir tôt une PR **en brouillon** vers `main` : la CI tourne à chaque push.

## 2. Ce que chaque lot peut modifier librement

| Fichiers | A | B | C | D |
|---|---|---|---|---|
| `src/inventory.py`, `tests/test_inventory.py` | ✅ | | | |
| `src/supervision.py`, `tests/test_supervision.py` | | ✅ | | |
| `src/logs.py`, `tests/test_logs.py` | | | ✅ | |
| `src/incidents.py`, `src/rapports.py`, `tests/test_incidents.py`, `tests/test_rapports.py` | | | | ✅ |
| **sa** zone de `main.py` (« ZONE LOT X ») | ✅ | ✅ | ✅ | ✅ |
| nouveaux fichiers de données de test dans `tests/donnees/<lot>/` | ✅ | ✅ | ✅ | ✅ |
| documentation de son module (lignes de son lot dans `exigences.md`, `plan-de-tests.md`, `sentinel-crash-test.md`) | ✅ | ✅ | ✅ | ✅ |

## 3. Fichiers communs : modification coordonnée uniquement (INT-22)

`src/models.py`, `src/config.py`, `src/affichage.py`, `src/exceptions.py`, `config.json`, `data/*`,
`main.py` **hors des zones**, `tests/test_cli.py`, `tests/test_architecture.py`, `docs/contracts.md`, `.github/`.

Procédure : ouvrir une issue « [CONTRAT] … » décrivant le besoin ; le responsable de l'intégration (Membre A)
fait la modification dans une **petite PR séparée** vers `main` ; chaque lot récupère ensuite `main`
(`git pull origin main` dans sa branche, **pas de rebase** d'une branche poussée).

## 4. Règles communes

- Respecter les signatures de [`../contracts.md`](../contracts.md) (vérifiées par les tests de contrat).
- Aucun `print()` ni `input()` dans `src/` ; l'affichage se fait dans sa zone de `main.py`, avec `src/affichage.py`.
- Les chiffres affichés proviennent **uniquement** des résultats réels du programme (jamais des maquettes).
- Lire tous les fichiers d'entrée en `encoding="utf-8-sig"` (INT-23) ; aucun réseau ; aucune donnée réelle.
- Chaque lot écrit **ses propres tests** : nominaux, limites, erreurs ; un test vérifie toujours un résultat réel.
- Les tests qui écrivent des fichiers utilisent `tempfile.TemporaryDirectory()`, jamais `out/`.
- Afficher les anomalies avec `affichage.format_anomalies(anomalies, config.max_console_anomalies)` (INT-20).
- Codes de sortie (INT-12) : 0 succès, 1 erreur métier, 3 non implémenté — plus aucun 3 à la livraison.
- Chacun commite avec **sa propre identité Git** ; aucune attribution artificielle ; aucun force push.
- Toute anomalie corrigée : fiche dans `journal-anomalies.md` + test de non-régression.

## 5. Ordre de fusion recommandé

1. **A** (inventaire) : les lots B et D ont besoin de machines valides pour leurs démonstrations complètes.
2. **B** et **C**, dans l'ordre où ils sont prêts.
3. **D** en dernier : il consomme les alertes de C et le bilan de B (rapports).

Chaque lot peut néanmoins être développé et testé **indépendamment**, avec des objets construits dans ses
tests (`Machine(...)`, `SshEvent(...)`, `Alert(...)`) : aucun lot n'attend le code d'un autre pour avancer.

## 6. Définition de « terminé » pour un lot

- [ ] Fonctions du contrat implémentées, `NotImplementedError` supprimés.
- [ ] Traitement enregistré dans `HANDLERS` (zone du lot), accessible par le menu **et** par la commande.
- [ ] Tests du plan de recette du lot automatisés et verts ; CI verte sur les 6 combinaisons.
- [ ] Cas du Crash Test du lot exécutés réellement et renseignés.
- [ ] Documentation à jour (états dans `exigences.md`, `plan-de-tests.md`).
- [ ] PR relue et approuvée par un autre membre, qui sait expliquer le code.
