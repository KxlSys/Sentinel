# Règles de contribution

## 1. Branches

| Préfixe | Usage | Exemple |
|---|---|---|
| `main` | version stable, **jamais de commit direct** | — |
| `feature/*` | fonctionnalité | `feature/ssh-detection` |
| `fix/*` | correction | `fix/r1-window-boundary` |
| `docs/*` | documentation | `docs/readme-demo` |
| `test/*` | tests | `test/incidents-persistence` |
| `chore/*` | maintenance, initialisation | `chore/project-foundation` |

Branches de travail prévues :

| Membre | Responsabilité | Branche |
|---|---|---|
| A | Architecture, inventaire, configuration, CLI | `feature/inventory-cli` |
| B | Supervision simulée | `feature/supervision` |
| C | Analyse SSH et détection | `feature/ssh-detection` |
| D | Alertes, incidents, rapports | `feature/incidents-reports` |

**Développement parallèle :** l'organisation historique est consignée dans le
[`journal d'équipe`](docs/journal-equipe.md). Les contributions au projet livré doivent suivre les
contrats et la documentation technique publiés.

**Ordre de démarrage.** Les branches `feature/*` ne sont créées **qu'après** la fusion de la PR de
fondation (`chore/project-foundation` → `main`), à partir de `main` à jour. Ainsi tout le monde part des
mêmes contrats. Chaque membre crée et pousse **lui-même** sa branche, avec son propre compte GitHub.

Flux de travail :

```bash
git switch main
git pull
git switch -c feature/ma-fonctionnalite
# ... travail, tests ...
git add <fichiers précis>
git commit -m "feat: implement inventory validation"
git push -u origin feature/ma-fonctionnalite
# puis ouvrir une Pull Request vers main
```

Pour récupérer les nouveautés de `main` sur sa branche : `git pull origin main` (fusion), **pas de rebase de branche déjà poussée**.

## 2. Messages de commit (Conventional Commits)

`<type>: <description courte à l'impératif, en anglais ou en français, mais cohérente>`

Types : `feat`, `fix`, `test`, `docs`, `refactor`, `chore`.

```text
feat: implement inventory validation
feat: implement simulated supervision
test: cover SSH detection edge cases
docs: document incident lifecycle
fix: prevent duplicate alerts
```

Un commit = un changement cohérent. Ne pas mélanger une fonctionnalité et une réorganisation de code.

## 3. Pull Requests

- **Obligatoire** pour toute intégration dans `main`.
- Remplir le modèle de PR (exigences concernées, vérifications).
- **Tests verts** en local et en CI avant fusion.
- **Relecture par un autre membre** (au moins une approbation). Le relecteur doit pouvoir expliquer le code relu.
- Modification d'un contrat (`docs/contracts.md`) : prévenir les membres concernés dans la PR.
- La fusion est faite par l'auteur **après** approbation et CI verte. Aucune fusion automatique.

## 4. Intégrité des contributions

- Chacun commite **avec sa propre identité Git** (`git config user.name` / `user.email`).
- **Aucune usurpation** : ne jamais commiter au nom d'un autre membre, ni attribuer artificiellement un commit.
- Le code écrit à plusieurs se déclare avec `Co-authored-by: Nom <email>` en fin de message.
- L'aide de l'IA est déclarée dans `docs/transparence-ia.md` et dans le journal d'équipe.
- **Aucun `git push --force`** (ni `--force-with-lease`) sur une branche partagée.

## 5. Qualité du code

- Python ≥ 3.11, bibliothèque standard ; toute dépendance externe doit être justifiée, déclarée et acceptée par l'équipe.
- Annotations de types sur les fonctions publiques ; docstrings en français.
- Pas de `print` dans `src/` (l'affichage est le rôle de `main.py`).
- Pas de seuil, chemin ou gravité codé en dur : tout passe par `config.json`.
- Respecter les dépendances autorisées entre modules (`docs/architecture.md`, vérifiées par les tests).
- Données de test **fictives** uniquement (IP des plages RFC 5737). Aucun secret, mot de passe ou donnée personnelle.

## 6. Tests

```bash
python -m compileall -q src main.py tests
python -m unittest discover -s tests -v
```

- Toute fonctionnalité arrive avec ses tests (voir `docs/plan-de-tests.md`, cas T01-T31).
- Pas de test vide, pas d'assertion artificielle (`assertTrue(True)`), pas de test qui réussit sans rien vérifier.
- Mettre à jour la colonne « État » de `docs/plan-de-tests.md` et `docs/exigences.md`.
- Toute anomalie corrigée est consignée dans `docs/journal-anomalies.md` avec un test de non-régression.
- Une case du Crash Test (`docs/sentinel-crash-test.md`) n'est passée à OK/KO qu'après une exécution réelle.

## 6 bis. Dépôt public

Le dépôt `KxlSys/Sentinel` est **public**. Avant chaque push, vérifier :
- aucune donnée réelle (journaux, inventaires, IP de production), aucun secret, aucun chemin personnel ;
- aucun document pédagogique original (PDF, DOCX : exclus par `.gitignore`) ;
- l'adresse e-mail Git utilisée : préférer l'adresse *noreply* fournie par GitHub
  (*Settings → Emails → Keep my email addresses private*).

## 7. Protections de branche recommandées (à configurer par le propriétaire du dépôt)

Sur GitHub → *Settings* → *Branches* → règle pour `main` :

- [x] Require a pull request before merging — *Require approvals : 1*
- [x] Dismiss stale pull request approvals when new commits are pushed
- [x] Require status checks to pass before merging — sélectionner les 6 jobs de la CI (Ubuntu / Windows × Python 3.11 / 3.12 / 3.13)
- [x] Require branches to be up to date before merging
- [x] Require conversation resolution before merging
- [x] Do not allow bypassing the above settings
- [ ] Allow force pushes — **désactivé**
- [ ] Allow deletions — **désactivé**

Ces réglages ne sont **pas** appliqués automatiquement : ils nécessitent l'action du propriétaire du dépôt.
