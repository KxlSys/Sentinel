# Journal des modifications

Format inspiré de [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/).
Version cible : **1.0.0** (remise du 7 décembre 2026).

## [Non publié]

### Ajouté — Phase 0 (FOUNDATION), 2026-11-30

- Structure du dépôt, `pyproject.toml` (aucune dépendance externe), `.editorconfig`, `.gitattributes`, `.gitignore`.
- `src/config.py` : chargement et validation complète de `config.json` (types, bornes, chemins, fuseau).
- `src/models.py` : structures de données communes ; table des transitions d'incident.
- `src/exceptions.py` : exceptions métier.
- `main.py` : menu CLI, `--help`, `--version`, `--config`, gestion des erreurs et codes de sortie.
- Squelettes contractuels de `inventory`, `supervision`, `logs`, `incidents`, `rapports` (non implémentés).
- Données fictives de démonstration avec cas limites (`data/`).
- 42 tests automatisés (configuration, CLI, modèles, architecture, données, contrats).
- CI GitHub Actions (Ubuntu + Windows, Python 3.11 + 3.12).
- Documentation : architecture, contrats, formats, matrice des exigences, plan de tests, planning,
  journal d'équipe, transparence IA, règles de contribution.
