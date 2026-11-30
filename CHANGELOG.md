# Journal des modifications

Format inspiré de [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/).
Version actuelle : **1.0.0.dev0** (développement). La version **1.0.0** sera attribuée à la
version effectivement qualifiée pour la livraison du 7 décembre 2026.

## [Non publié] — 1.0.0.dev0

### Ajouté — P0-FINAL (consolidation), 2026-11-30

- Mode **commandes** en complément du menu : `inventory [--environment]`, `supervision`, `analyze`,
  `incidents`, `report` ; option `--no-color` ; code de sortie 3 pour une fonctionnalité non implémentée.
- `src/affichage.py` : bannière, tableaux alignés, statuts, couleurs ANSI facultatives
  (désactivées si sortie redirigée ou `NO_COLOR`).
- Champ `Anomaly.code` (codes d'anomalie stables).
- Tests : présentation, mode commandes, structure (imports sans effet de bord, pas de `print`/`input`
  dans `src/`, bloc `__main__`, noms de modules, cohérence de version), intégration et non-régression
  UTF-8 — **68 tests** (42 auparavant).
- Configuration VS Code portable (`.vscode/launch.json`, `.vscode/settings.json`).
- CI : ajout de Python 3.13, vérification de `--help`.
- Documentation : registre des décisions (CDC / S3 / INT), journal des anomalies, Sentinel Crash Test,
  guide de débogage, guide `demo_assr`, préparation de la soutenance, dossier `docs/exemples/`.

### Modifié — P0-FINAL

- Version `1.0.0` → `1.0.0.dev0` (le logiciel n'est pas encore qualifié).
- Contrats : règles de validation de l'inventaire (rejet machine / service), supervision déterministe
  (ex aequo), stratégie de déduplication et d'identifiants d'alertes approfondie, limites de la persistance.
- `main.py` : correction de l'encodage extraite dans `configure_output_encoding()` et testée.

### Corrigé

- **ANO-P0-001** — sortie console non UTF-8 sous Windows lorsqu'elle est redirigée (corrigé avant le
  premier commit, test de non-régression ajouté en P0-FINAL).

### Ajouté — Phase 0 (FOUNDATION), 2026-11-30

- Structure du dépôt, `pyproject.toml` (aucune dépendance externe), `.editorconfig`, `.gitattributes`, `.gitignore`.
- `src/config.py` : chargement et validation complète de `config.json`.
- `src/models.py`, `src/exceptions.py`, `main.py` (menu).
- Squelettes contractuels de `inventory`, `supervision`, `logs`, `incidents`, `rapports` (non implémentés).
- Données fictives de démonstration avec cas limites, CI GitHub Actions, 42 tests, documentation initiale.
