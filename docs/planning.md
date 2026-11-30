# Planning (accéléré)

Remise et soutenance : **lundi 7 décembre 2026**.
Le cahier des charges prévoit 14 jours ; l'équipe adopte un planning resserré sur 8 jours.

| Date | Phase | Objectifs | Résultat vérifiable | Responsables |
|---|---|---|---|---|
| Lun. 30 nov. | 0 — Fondations | architecture, contrats, config, CI, données, docs | `python main.py` démarre ; tests Phase 0 verts ; PR `chore/project-foundation` | A (+ revue de tous) |
| Mar. 1 déc. | Développement parallèle | chacun sur sa branche `feature/*`, à partir de `main` à jour | premières PR ouvertes (brouillon) | A, B, C, D |
| Mer. 2 déc. | 1-2 — Inventaire, supervision, parsing | F1 complet ; F2 complet ; parsing F3 | T01-T15 automatisés ; menus 1 et 2 fonctionnels | A, B, C |
| Jeu. 3 déc. | 3 — Détection et incidents | R1/R2 ; alertes ; incidents ; persistance | T16-T28 automatisés | C, D |
| Ven. 4 déc. | Intégration | menus 3-5 câblés ; exports ; résumé | parcours complet du menu sur les données de démo ; T29-T30 | tous |
| Sam. 5 déc. | Tests et audit | données inédites, cas limites, revue croisée | T31 ; ≥ 30 tests ; CI verte ; audit externe | tous |
| Dim. 6 déc. | Documentation et répétition | README, doc 2-3 pages, rapports exemples, journal, diapositives | livrables §10 complets ; répétition chronométrée (20 min) | tous |
| Lun. 7 déc. | Remise et soutenance | tag `v1.0.0`, remise | démonstration exécutable | tous |

## Points de contrôle

- **Chaque soir** : PR à jour, CI verte, `docs/exigences.md` et `docs/plan-de-tests.md` mis à jour, entrée dans `docs/journal-equipe.md`.
- **Fin du 3 déc.** : si R1/R2 ou la persistance ne sont pas testées, l'intégration du 4 est replanifiée en priorité sur ces points (fonctionnalités obligatoires avant toute extension).
- **Gel des fonctionnalités** : samedi 5 déc. au soir. Ensuite, corrections et documentation uniquement.
- Extensions facultatives (§15) : seulement si F1-F6 sont « Fait » dans la matrice.

## Risques identifiés

| Risque | Mitigation |
|---|---|
| Planning très court (8 jours) | contrats figés en Phase 0, développement parallèle, tests par module |
| Incompatibilités à l'intégration | tests de contrat + règle de dépendances vérifiés en CI |
| Membre indisponible | chaque module a un relecteur qui le connaît (revue de PR obligatoire) |
| Code compris par un seul membre | §12 : chacun doit pouvoir expliquer tout module ; séance de relecture croisée le 5 déc. |
