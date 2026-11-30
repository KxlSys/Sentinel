# Journal d'équipe

Livrable obligatoire (cahier des charges §10) : répartition, jalons, difficultés,
contributions et utilisation déclarée des outils d'IA.

**Règle :** chacun consigne **ses propres** contributions, réellement effectuées.
Pas d'entrée écrite pour un autre membre. L'usage de l'IA est déclaré ici ET dans `docs/transparence-ia.md`.

## 1. Équipe

| Membre | Nom (à compléter par l'intéressé·e) | Responsabilité | Branche | Relecteur principal |
|---|---|---|---|---|
| A | | Architecture, inventaire, configuration, CLI | `feature/inventory-cli` | |
| B | | Supervision simulée | `feature/supervision` | |
| C | | Analyse SSH et détection R1/R2 | `feature/ssh-detection` | |
| D | | Alertes, incidents, rapports | `feature/incidents-reports` | |

## 2. Jalons

| Date | Jalon | Atteint ? | Commentaire |
|---|---|---|---|
| 30/11 | Fondations (Phase 0) | En attente de validation | socle préparé avec assistance IA (voir transparence) |
| 02/12 | Inventaire, supervision, parsing | | |
| 03/12 | Détection et incidents | | |
| 04/12 | Intégration | | |
| 05/12 | Tests et audit | | |
| 06/12 | Documentation et répétition | | |
| 07/12 | Remise et soutenance | | |

## 3. Entrées quotidiennes

Copier le modèle ci-dessous pour chaque entrée.

```markdown
### AAAA-MM-JJ — Membre X (nom)

**Réalisé :**
- (PR / commits : lien ou SHA court)

**Tests écrits ou exécutés :**
- (nom du test, résultat)

**Difficultés rencontrées :**
-

**Décisions prises (et avec qui) :**
-

**Aide IA utilisée :** non / oui → outil, objet, ce que j'ai vérifié moi-même

**Prochaine étape :**
-
```

### 2026-11-30 — Phase 0 (FOUNDATION)

**Réalisé :** structure du dépôt, contrats d'interface, `config.py`, menu CLI, données fictives,
CI, documentation initiale. Travail **généré par Claude (assistant IA)** à partir d'instructions
rédigées avec ChatGPT ; aucun membre n'a encore relu ni validé ce code.

**Tests :** 42 tests automatisés exécutés par l'assistant IA (Windows, Python 3.13.14) — tous réussis.

**À faire par l'équipe :** relire chaque fichier, valider ou corriger les décisions listées dans
le rapport de Phase 0 (fenêtre inclusive, résolution des chemins, rejet machine vs service…),
compléter les noms ci-dessus.

## 4. Bilan final (à rédiger le 6/12)

- Répartition effective du travail :
- Principales difficultés :
- Ce que nous ferions différemment :
