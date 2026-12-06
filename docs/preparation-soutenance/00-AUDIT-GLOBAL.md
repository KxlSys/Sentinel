# 00 — Audit global d'ASSR Sentinel (préparation de la soutenance)

> Audit pédagogique et fonctionnel réalisé le **05/12/2026** par Claude (assistant IA), à la demande de l'équipe.
> Il ne modifie **aucune** logique métier : il décrit le code tel qu'il est, avec ses limites.
> **Mise à jour v1.2.1 (05/12/2026)** : les trois anomalies relevées (§5) sont corrigées sur la branche
> `fix/pre-soutenance-robustness` ; les chiffres, lignes et statuts de ces fiches correspondent à la v1.2.1.
> Les noms des étudiants et leurs contributions historiques ne sont **pas** connus de l'assistant IA et ne sont donc pas
> indiqués ici : chaque membre complète lui-même ce qui le concerne.

## 1. Sources utilisées

| Source | Emplacement | Publiée dans le dépôt ? |
|---|---|---|
| Cahier des charges (CDC) « ASSR Sentinel — 2 semaines » | document de l'enseignant (copie locale .docx et PDF) | **Non** (document de l'enseignant) |
| Support S3 « Professionnaliser une application Python » | document de l'enseignant (copie locale .docx) | **Non** |
| Code, tests, documentation | ce dépôt, branche `main` | Oui |

Les exigences citées dans ces fiches sont reprises **mot pour mot ou résumées** à partir du CDC (§ numérotés).
Aucune exigence n'a été ajoutée.

## 2. État réel vérifié

| Élément | Valeur vérifiée (05/12/2026) | Comment |
|---|---|---|
| Version du logiciel | **1.2.1** (auditée en 1.2.0) | `python main.py --version` → `ASSR Sentinel 1.2.1` ; `src/__init__.py` |
| Branche de référence qualifiée | `main` | `git status`, `git rev-parse` |
| SHA audité | `60ff185f821067059082d31a6f55fff3612318f2` | `HEAD` = `origin/main` |
| PR #5 (v1.2.0) | **fusionnée** (commit de fusion `60ff185` « Merge pull request #5 ») | `git log --merges` |
| Tag `v1.2.0` | objet `4ed63ae` → commit `60ff185` | `git ls-remote --tags origin` |
| Tag `v1.1.0` | → `178d91e` (fusion PR #4, interface web) | idem |
| Tag `v1.0.0` | → `bcb2f15` (fusion PR #3, CLI seule) | idem |
| Tests v1.2.0 (avec Flask / sans Flask) | 214 réussis / 174 réussis + 40 ignorés | `python -m unittest discover -s tests` |
| Tests **v1.2.1** (avec Flask, `.venv`) | **223 exécutés, tous réussis** | `python -m unittest discover -s tests` et `python -m unittest` |
| Tests **v1.2.1** (sans Flask, Python seul) | **223 exécutés : 180 réussis, 43 ignorés (web)** | mêmes commandes, Python sans paquet |
| Branche de ce travail | `docs/preparation-soutenance` (créée depuis `60ff185`) | — |

## 3. Synthèse en une page

**Le socle obligatoire (F1 à F6) est réalisé et fonctionne** sur les données de démonstration et sur le jeu
inédit (`donnees_inedites/`), en ligne de commande, sans réseau et sans paquet externe. Les résultats ont été
**rejoués pendant cet audit** (voir `12-SCENARIO-DEMONSTRATION.md`).

| Domaine | Verdict | Détail |
|---|---|---|
| F1 Inventaire et configuration | CONFORME | réserve ANO-AUDIT-002 (port `²`) levée en v1.2.1 |
| F2 Supervision simulée | CONFORME | contrôle TCP réel **non réalisé** (facultatif d'après le CDC) |
| F3 Journaux SSH, R1/R2 | CONFORME | — |
| F4 Alertes et incidents | CONFORME | — |
| F5 Sauvegarde et rapports | CONFORME | — |
| F6 Interface et intégration | CONFORME | menu + mode commandes |
| Livrables §10 | PARTIELLEMENT CONFORME | journal d'équipe et noms des membres **à compléter par les étudiants** |
| Interface web | extension facultative (CDC §15) | ne remplace pas la CLI |

Détail exigence par exigence : [`01-CONFORMITE-CAHIER-DES-CHARGES.md`](01-CONFORMITE-CAHIER-DES-CHARGES.md).

## 4. Cartographie complète des fichiers

Répartition selon le CDC §8 : **A** Inventaire et CLI · **B** Supervision · **C** Journaux et détection ·
**D** Incidents et rapports · **Commun** = tout le monde.

### 4.1 Moteur (ligne de commande, bibliothèque standard uniquement)

| Fichier | Rôle | Fonctions / classes principales | Importe | Utilisé par | CDC | Tests | Membre |
|---|---|---|---|---|---|---|---|
| `main.py` | point d'entrée : arguments, menu, codes de sortie | `build_parser` (l. 89), `run_menu` (l. 139), `run_feature` (l. 73), `main` (l. 188), `FEATURES`, `HANDLERS` | `argparse`, `src.*` | l'utilisateur | F6 | `tests/test_cli.py` | A |
| `config.json` | seuils, chemins, options | — | — | `src/config.py` | F1, F6 | `test_config.py` | A |
| `src/config.py` | lecture + validation de la configuration | `load_config` (l. 73), `parse_config` (l. 99), `parse_timezone` (l. 170), `_require_*` (l. 201-233), `_resolve_path` (l. 236), `_parse_rule` (l. 248) | `json`, `re`, `datetime`, `pathlib` | `main.py`, `web/jeux.py` | F1, F6 | `tests/test_config.py` | A |
| `src/inventory.py` | F1 : chargement JSON/CSV, validation | `load_inventory` (l. 36), `is_valid_ipv4` (l. 60), `filter_by_environment` (l. 71), `_records_from_json` (l. 82), `_records_from_csv` (l. 94), `_validate` (l. 127), `_parse_service` (l. 180), `_to_int` (l. 204) | `csv`, `ipaddress`, `json`, `math` | `commandes.py`, web | F1 | `tests/test_inventory.py` | A |
| `src/commandes.py` | les 5 traitements (charger → appeler → afficher) | `run_inventory` (l. 58), `run_supervision` (l. 85), `run_analyze` (l. 124), `run_incidents` (l. 172), `run_report` (l. 294), `RunOptions` (l. 36) | tous les modules métier | `main.py` | F6 | `tests/test_cli.py` | A (CLI) ; chaque membre pour sa fonction |
| `src/affichage.py` | tableaux, couleurs, bannière | `format_table` (l. 144), `format_anomalies` (l. 173), `color_supported` (l. 64), `banner` (l. 98) | `os`, `re` | `commandes.py`, `main.py` | F6 | `tests/test_affichage.py` | A |
| `src/supervision.py` | F2 : supervision simulée | `load_scenarios` (l. 26), `run_simulation` (l. 53), `_parse_entry` (l. 95), `_choose` (l. 119), `_count` (l. 132) | `json`, `datetime` | `commandes.py`, web | F2 | `tests/test_supervision.py` | B |
| `src/logs.py` | F3 : lecture des journaux, statistiques, R1/R2 | `parse_line` (l. 46), `parse_files` (l. 63), `event_id` (l. 104), `compute_failure_stats` (l. 114), `top_failing_ips` (l. 120), `detect_r1` (l. 132), `detect_r2` (l. 167), `_split` (l. 198) | `re`, `hashlib`, `ipaddress`, `collections` | `commandes.py`, web | F3 | `tests/test_logs.py` | C |
| `src/incidents.py` | F4/F5 : alertes, incidents, transitions, persistance | `write_json_atomic` (l. 31), `load_incidents` (l. 49), `save_incidents` (l. 54), `load_alerts` (l. 58), `merge_alerts` (l. 67), `create_incident` (l. 86), `create_incident_from_alert` (l. 100), `get_incident` (l. 108), `change_status` (l. 117), `*_to_dict` / `*_from_dict` (l. 136-169) | `json`, `os`, `tempfile` | `commandes.py`, `rapports.py`, web | F4, F5 | `tests/test_incidents.py` | D |
| `src/rapports.py` | F5 : exports CSV / JSON / TXT | `export_supervision_csv` (l. 18), `export_alerts_incidents_json` (l. 34), `build_text_summary` (l. 51), `export_text_summary` (l. 95) | `csv`, `src.incidents` | `commandes.py`, web | F5 | `tests/test_rapports.py` | D |
| `src/models.py` | structures de données communes | énumérations (l. 27-72), `ALLOWED_TRANSITIONS` (l. 68), `Anomaly` (l. 81), `Machine` (l. 112), `SupervisionReport` (l. 171), `SshEvent` (l. 196), `Alert` (l. 244), `Incident` (l. 268) | `dataclasses`, `enum` | tous | F1-F5 | `tests/test_models.py` | Commun |
| `src/exceptions.py` | erreurs métier | `SentinelError` et 10 sous-classes | — | tous | F6 | indirectement partout | Commun |
| `src/__init__.py` | version, nom | `__version__ = "1.2.1"` | — | `main.py`, web | — | `test_architecture.py` | Commun |

### 4.2 Données fictives

| Dossier / fichier | Contenu | Membre |
|---|---|---|
| `data/inventory.json`, `data/inventory.csv` | inventaire de démonstration (8 machines lues, 3 valides, 6 anomalies) | A |
| `data/scenarios.json` | scénario de supervision | B |
| `data/ssh.log` | journal SSH (41 lignes) | C |
| `donnees_inedites/` | jeu **inédit** : `inventaire.csv`, `scenarios.json`, `auth.log`, `vide.log`, `config.json` (R2 = 3, fuseau +01:00) | Commun |
| `exemples_import/` | fichiers d'exemple pour l'import web (dont un fichier invalide) | Commun (web) |
| `docs/exemples/` | rapports exemples générés par le logiciel (CSV, JSON, TXT) — livrable CDC §10 | D |

### 4.3 Tests

| Fichier | Nombre | Cible | Membre |
|---|---|---|---|
| `tests/test_inventory.py` | 22 | F1 | A |
| `tests/test_config.py` | 28 | configuration | A |
| `tests/test_cli.py` | 35 | menu, commandes, processus réel, données inédites | A (+ tous) |
| `tests/test_affichage.py` | 20 | affichage | A |
| `tests/test_supervision.py` | 11 | F2 | B |
| `tests/test_logs.py` | 26 | F3 | C |
| `tests/test_incidents.py` | 17 | F4/F5 | D |
| `tests/test_rapports.py` | 6 | F5 | D |
| `tests/test_models.py` | 4 | structures | Commun |
| `tests/test_architecture.py` | 11 | règles d'architecture, données | Commun |
| `tests/test_web.py` | 43 | interface web (ignorés sans Flask) | Commun |
| `tests/_helpers.py` | — | outils de test | Commun |

> Nombres par fichier comptés avec le chargeur `unittest` (v1.2.1, 05/12/2026) : 22+28+35+20+11+26+17+6+4+11+43 = **223**
> (v1.2.0 : 214 ; +9 tests de non-régression des anomalies d'audit).
> Détail et classification : [`08-GIT-GITHUB-ET-TESTS.md`](08-GIT-GITHUB-ET-TESTS.md).

### 4.4 Interface web (extension facultative)

| Fichier | Rôle |
|---|---|
| `wsgi.py` | point d'entrée WSGI (`app = create_app()`), lancement de développement sous `if __name__ == "__main__"` |
| `web/app.py` | création de l'application Flask, CSRF, en-têtes de sécurité, pages d'erreur |
| `web/routes.py` | pages (GET) et actions (POST) |
| `web/services.py` | appelle le moteur `src/` et met en forme pour les pages |
| `web/jeux.py` | jeux de données (démonstration, inédit, importé), dossiers de résultats isolés |
| `web/imports.py` | import et validation de fichiers |
| `web/historique.py` | historique des 50 dernières opérations |
| `web/stockage.py` | verrou d'écriture et lecture/écriture JSON |
| `web/templates/*.html`, `web/static/` | gabarits Jinja2, CSS, JavaScript |
| `config.web.json`, `requirements.txt` | configuration web, dépendances déclarées (Flask, waitress) |

### 4.5 Documentation et outillage

`README.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `pyproject.toml`, `.github/workflows/ci.yml` (CI : Ubuntu et
Windows × Python 3.11, 3.12, 3.13 = 6 jobs), `docs/` (documentation technique, formats, contrats, décisions,
plan de tests, Crash Test, journal d'équipe, transparence IA, soutenance, guides).

## 5. Anomalies relevées pendant l'audit

Aucune anomalie **bloquante**. Trois anomalies **non bloquantes**, documentées, puis **corrigées en v1.2.1** après
validation (reproduction, test en échec, correction minimale, test réussi ; détail : `docs/journal-anomalies.md`) :

| Id | Gravité | Résumé | État | Fiche |
|---|---|---|---|---|
| ANO-AUDIT-001 | faible | `python -m unittest` **sans** `discover -s tests` et **sans Flask** : 1 erreur d'import (`web`) | corrigée (v1.2.1) | `08` §3 |
| ANO-AUDIT-002 | moyenne | un port CSV écrit `²` (chiffre Unicode) arrête tout l'inventaire (CLI : code 1 ; web : erreur 500 + fichier orphelin) | corrigée (v1.2.1) | `02` §9 |
| ANO-AUDIT-003 | faible | un fichier `incidents.json` modifié à la main avec un identifiant `INC-ABC` empêche la création d'incident | corrigée (v1.2.1) | `05` §9 |

Une anomalie réelle **déjà corrigée** pendant le développement sert d'exemple de cycle complet :
**ANO-DEV-001** (doublon CSV), voir `docs/journal-anomalies.md` et `08-GIT-GITHUB-ET-TESTS.md`.

## 6. Écarts documentaires constatés

| Document | Écart | Proposition |
|---|---|---|
| `docs/soutenance.md` diapositive 5 | indiquait « 174 tests » | **corrigé en v1.2.1** : 223 (dont 43 web), comme le PowerPoint |
| `docs/soutenance.md` et notes de la diapositive 3 | l'inventaire était présenté par le **membre B** alors que le CDC §8 le confie au **membre A** | **corrigé en v1.2.1** : A (inventaire) puis B (supervision) |
| `docs/journal-equipe.md` | noms, branches `feature/inventory-cli`… (jamais créées), jalons et bilan **vides** | à compléter **par les étudiants** |
| `docs/soutenance/ASSR-Sentinel-Soutenance.pptx` | « Prénom NOM » ×4 | à remplacer par les étudiants |
| `docs/guide-etudiant.md`, `docs/documentation-technique.md` | citaient « 174 tests » | **corrigé en v1.2.1** : 223 (180 sans Flask) |
| `README.md` | annonçait macOS sans vérification | **corrigé en v1.2.1** : « macOS non vérifié » |

Les noms, le journal d'équipe et le bilan restent **à compléter par les étudiants** (jamais par l'IA).

## 7. Documents produits

| Fichier | Pour qui |
|---|---|
| [`01-CONFORMITE-CAHIER-DES-CHARGES.md`](01-CONFORMITE-CAHIER-DES-CHARGES.md) | tous |
| [`02-MEMBRE-A-INVENTAIRE-CLI.md`](02-MEMBRE-A-INVENTAIRE-CLI.md) | A |
| [`03-MEMBRE-B-SUPERVISION.md`](03-MEMBRE-B-SUPERVISION.md) | B |
| [`04-MEMBRE-C-JOURNAUX-DETECTION.md`](04-MEMBRE-C-JOURNAUX-DETECTION.md) | C |
| [`05-MEMBRE-D-INCIDENTS-RAPPORTS.md`](05-MEMBRE-D-INCIDENTS-RAPPORTS.md) | D |
| [`06-ARCHITECTURE-COMMUNE.md`](06-ARCHITECTURE-COMMUNE.md) | tous |
| [`07-COMPRENDRE-INTERFACE-WEB.md`](07-COMPRENDRE-INTERFACE-WEB.md) | tous |
| [`08-GIT-GITHUB-ET-TESTS.md`](08-GIT-GITHUB-ET-TESTS.md) | tous |
| [`09-QUESTIONS-SOUTENANCE.md`](09-QUESTIONS-SOUTENANCE.md) | tous (10 par membre + 15 communes) |
| [`10-EXERCICES-PRATIQUES.md`](10-EXERCICES-PRATIQUES.md) | tous (énoncés seuls) |
| [`11-CORRECTIONS-EXERCICES.md`](11-CORRECTIONS-EXERCICES.md) | à ouvrir **après** avoir cherché |
| [`12-SCENARIO-DEMONSTRATION.md`](12-SCENARIO-DEMONSTRATION.md) | tous |
| [`13-REPARTITION-SOUTENANCE.md`](13-REPARTITION-SOUTENANCE.md) | tous |

## 8. Ce que les étudiants doivent encore faire eux-mêmes

1. Écrire leurs **noms** (journal d'équipe, PowerPoint).
2. Rédiger **leurs propres** entrées du journal d'équipe (contributions réelles, difficultés, usage de l'IA).
3. Relire **leur** fiche (02 à 05) **avec le code ouvert**, faire les exercices **sans** la correction.
4. **Rejouer** eux-mêmes le Crash Test et la démonstration (les passages consignés ont été faits par l'IA).
5. Savoir présenter les anomalies ANO-AUDIT-001 à 003 (corrigées en v1.2.1) : reproduction, cause, test.
6. Compléter le bilan S3 : noms, une anomalie trouvée, une correction, le résultat du nouveau test, un risque restant.
