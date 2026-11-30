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

### 2026-11-30 — P0-FINAL (consolidation et publication)

**Réalisé :** prise en compte du support S3, arbitrages techniques (`decisions.md`), mode commandes,
couche d'affichage, documentation de l'anomalie ANO-P0-001 et test de non-régression, publication sur
`KxlSys/Sentinel` et ouverture d'une PR en brouillon. Travail **généré par Claude (assistant IA)** sur
instruction de l'équipe, après audit de ChatGPT. **Aucune relecture humaine** à ce jour.

**Tests :** 68 tests exécutés par l'assistant IA — tous réussis.

**À faire par l'équipe :** relire la PR, confirmer les décisions INT, chaque membre crée sa branche
`feature/*` **après** fusion de la PR de fondation.

### 2026-11-30 — P0-GATE (qualification finale)

**Réalisé :** arbitrages définitifs, 5 anomalies corrigées avec tests de non-régression, préparation du
développement parallèle (`docs/missions/`). Travail **généré par Claude (assistant IA)**. **Aucune relecture humaine** à ce jour.

**Tests :** 86 tests exécutés par l'assistant IA — tous réussis.

**À faire par l'équipe :** lire sa fiche de mission ; après fusion autorisée de la PR #1, créer sa branche.

### 2026-11-30 — Implémentation (branche `feature/core`)

**Réalisé :** application complète (F1 à F6), 166 tests, Crash Test 10/10, rapports exemples, documentation
technique. Travail **généré par Claude (assistant IA)**. **Aucune relecture humaine** à ce jour.

**À faire par l'équipe :** chaque membre relit et sait expliquer son module (A : `inventory.py`,
B : `supervision.py`, C : `logs.py`, D : `incidents.py` / `rapports.py`), rejoue le Crash Test, prépare un jeu
de données inédit (T31) et complète ce journal avec ses contributions réelles.

### 2026-11-30 — Contribution d'un membre de l'équipe (nom à compléter par l'intéressé·e)

**Reçu :** une implémentation indépendante complète (`assr-sentinel.zip` : `main.py`, `config.json`, `README.md`,
modules `src/`, 13 tests, données de démonstration).
**Repris dans le projet :** le journal `auth.log` (sans modification) et les cas de l'inventaire et des scénarios,
convertis en **jeu de données inédit** (`donnees_inedites/`) ; deux idées de tests (inventaire CSV vide,
ligne de journal sans date).
**Utilité constatée :** les résultats attendus décrits dans son README (R1 sur `203.0.113.10`, R2 sur `admin`,
4 lignes non reconnues) sont **identiques** à ceux de Sentinel : validation croisée de deux implémentations.
Ses données ont aussi révélé l'anomalie ANO-DEV-001 (doublon en CSV), corrigée.
**Non repris :** son architecture (dictionnaires, format CSV `;`), incompatible avec les formats publiés.

*Ce paragraphe décrit les fichiers reçus ; le membre concerné complète lui-même son entrée (tâches, difficultés,
usage de l'IA).*

### 2026-11-30 — Finalisation (branche `feature/core`)

**Réalisé :** présentation de l'interface (bannière, couleurs, tableaux), captures réelles, jeu inédit,
175 tests, documentation finale, contenu de la soutenance. Travail **généré par Claude (assistant IA)**.

## 4. Bilan final (à rédiger le 6/12)

Modèle détaillé : [`preparation-soutenance.md`](preparation-soutenance.md) §4 (membres, contributions réelles,
anomalie trouvée, correction, résultat du nouveau test, risque restant).

- Répartition effective du travail :
- Principales difficultés :
- Ce que nous ferions différemment :
