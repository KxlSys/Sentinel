# Annexe de transparence — utilisation de l'IA générative

Cahier des charges §12 : l'IA est autorisée, mais toute portion de code conservée doit être
**comprise et défendue** par les membres. Cette annexe est tenue à jour pendant tout le projet.

## 1. Outils utilisés

| Outil | Rôle | Depuis |
|---|---|---|
| ChatGPT (OpenAI) | Consultant technique et auditeur : rédaction des instructions de phase, revue indépendante des rapports | Phase 0 |
| Claude (Anthropic), via Claude Code | Assistant de développement : génération du code, des tests, des données fictives et de la documentation, exécution des tests | Phase 0 |

## 2. Phase 0 — FOUNDATION (30/11/2026)

### Nature des propositions générées

Claude a produit **l'intégralité** du contenu initial du dépôt à partir d'une instruction de phase détaillée :

- arborescence, `pyproject.toml`, `.gitignore`, `.editorconfig`, `.gitattributes` ;
- `src/config.py` (implémentation complète), `src/models.py`, `src/exceptions.py`, `main.py` (menu) ;
- les squelettes `inventory.py`, `supervision.py`, `logs.py`, `incidents.py`, `rapports.py`
  (signatures + `NotImplementedError`, sans code métier) ;
- 42 tests automatisés, données fictives (`data/`), workflow CI, modèles GitHub ;
- toute la documentation de `docs/`, `README.md`, `CONTRIBUTING.md`, `CHANGELOG.md`.

### Exemple de prompt (extrait)

> « Tu interviens en qualité d'agent de développement technique principal du projet ASSR Sentinel […]
> Cette phase doit exclusivement établir les fondations du projet […] Ne pas développer intégralement
> les fonctionnalités métier à cette étape. […] Aucun faux test, aucun test vide présenté comme réussi. »

### Vérifications effectivement réalisées

| Vérification | Par | Résultat |
|---|---|---|
| Lecture du cahier des charges PDF (extraction texte) | Claude | exigences F1-F6, cas limites §6, livrables §10 recensés |
| `python -m compileall -q src main.py tests` | Claude | OK |
| `python -m unittest discover -s tests -v` | Claude | 42 tests, tous réussis (Windows 11, Python 3.13.14) |
| `python -m json.tool` sur `config.json` et `data/*.json` | Claude | OK |
| Lancement réel de `main.py` (menu, choix invalide, config absente, `--help`) | Claude | comportement conforme, codes de sortie 0 / 1 |
| CI GitHub Actions | — | **non exécutée** (aucun dépôt distant à ce stade) |
| Exécution sous Python 3.11 / 3.12, Linux, macOS | — | **non vérifiée localement** (prévue via la CI) |
| Relecture humaine du code | — | **pas encore effectuée** |

### Ce que l'équipe doit encore comprendre et valider

- [ ] `config.py` : pourquoi `True` est refusé comme entier ; résolution des chemins depuis le dossier de la config.
- [ ] `models.py` : rôle de chaque dataclass, `StrEnum`, table `ALLOWED_TRANSITIONS`.
- [ ] `main.py` : codes de sortie, gestion de `EOFError` / `KeyboardInterrupt`, injection de `input_func` pour les tests.
- [ ] `tests/test_architecture.py` : analyse des imports avec `ast`.
- [ ] Stratégies prévues (`docs/contracts.md` §8) : déduplication par empreinte + rang d'occurrence, `alert_id` stable, écriture atomique.
- [ ] Décisions à valider : fenêtre inclusive, rejet d'une machine entière si un service est invalide, service sans scénario = ERROR.

## 3. Phases suivantes

Pour chaque phase, ajouter : outil, objet de l'aide, extrait de prompt, ce qui a été conservé/modifié,
vérifications **réellement** faites et par qui. Ne jamais déclarer une vérification humaine qui n'a pas eu lieu.

| Date | Membre | Outil | Objet | Conservé / modifié | Vérification |
|---|---|---|---|---|---|
| | | | | | |
