# 08 — Git, GitHub et tests

## Partie 1 — Git et GitHub

### 1.1 Les mots à connaître

| Mot | Sens |
|---|---|
| **Dépôt** (repository) | dossier suivi par Git : tout l'historique du projet |
| **Commit** | photo datée et signée d'un état du code, identifiée par un **SHA** (ex. `60ff185…`) |
| **Branche** | ligne de travail ; `main` = version de référence |
| **Pull Request (PR)** | demande de fusion d'une branche dans `main`, relue et testée par la CI avant fusion |
| **Fusion** (merge) | intégration d'une branche ; ici par **commit de fusion** (« Merge pull request #5 ») |
| **Tag** | étiquette fixe sur un commit : `v1.0.0`, `v1.1.0`, `v1.2.0` |
| **Release** | page GitHub associée à un tag (notes de version, archive .zip) |
| **CI** (GitHub Actions) | tests lancés automatiquement à chaque push / PR (`.github/workflows/ci.yml`) |
| **origin** | le dépôt distant GitHub `KxlSys/Sentinel` |

### 1.2 Historique réel du projet (vérifié le 05/12/2026)

| Version | Tag → commit | Contenu | État réel |
|---|---|---|---|
| **v1.0.0** | `v1.0.0` → `bcb2f15` (fusion PR #3, 30/11) | **CLI** complète : F1-F6, 174 tests | publiée (tag + release) |
| **v1.1.0** | `v1.1.0` → `178d91e` (fusion PR #4, 30/11) | + **interface web** Flask (lecture et actions de base) ; 189 tests | publiée |
| **v1.2.0** | `v1.2.0` → `60ff185` (fusion PR #5, 01/12) | + web **interactif** : import, jeux de données, exécutions à la demande, historique ; 214 tests | publiée ; **version actuelle de `main`** |
| (fiches) | branche `docs/preparation-soutenance` | ces fiches pédagogiques, aucun code modifié | fusionnée dans `main` (PR #6, `0a496c2`) |
| **v1.2.1** (préparée) | branche `fix/pre-soutenance-robustness` | correctifs ANO-AUDIT-001 à 003, 223 tests ; aucune nouvelle fonctionnalité | PR ouverte, **non fusionnée** ; tag **non créé** (en attente de validation) |

PR antérieures : #1 (fondations), #2 (fonctionnalités F1-F6). Les commits sont enregistrés sous l'identité Git du
compte propriétaire du dépôt et ont été **produits par l'assistant IA** sur instruction de l'équipe (voir
`docs/journal-equipe.md` et `docs/transparence-ia.md`). **L'historique ne doit pas être réécrit** pour attribuer
des commits a posteriori : les contributions humaines se déclarent dans le journal d'équipe.

### 1.3 CI

Matrice : `ubuntu-latest` et `windows-latest` × Python 3.11, 3.12, 3.13 = **6 jobs**. Chaque job : compilation
(`compileall`), tests **sans** dépendance (43 tests web ignorés en v1.2.1), installation de `requirements.txt`, tests **avec** Flask.

### 1.4 Commandes utiles

```bash
git status                      # état du dossier
git log --oneline -10           # derniers commits
git tag                         # v1.0.0 v1.1.0 v1.2.0
git show v1.2.0 --stat          # ce que contient un tag
git switch main                 # revenir sur la version de référence
```

### 1.5 Restaurer une ancienne version (sans rien casser)

```bash
# Consulter v1.0.0 (CLI seule) dans un dossier à part : main n'est pas touché
git worktree add ../sentinel-v1.0.0 v1.0.0
cd ../sentinel-v1.0.0 && python main.py --version        # ASSR Sentinel 1.0.0
cd - && git worktree remove ../sentinel-v1.0.0

# Ou, plus simple : basculer temporairement (mode « HEAD détachée »), puis revenir
git switch --detach v1.0.0
git switch main
```

Sans Git : télécharger l'archive `.zip` de la release voulue sur GitHub. **Ne jamais** déplacer ou supprimer un tag
publié, et ne jamais faire de `push --force`.

## Partie 2 — Tests

### 2.1 Résultats réels (v1.2.1, Windows 11, Python 3.13)

| Commande | Environnement | Résultat |
|---|---|---|
| `python -m unittest discover -s tests` | `.venv` avec Flask 3.1.3 | **Ran 223 tests — OK** |
| `python -m unittest discover -s tests` | Python seul (sans Flask) | **Ran 223 tests — OK (skipped=43)** → 180 réussis |
| `python -m unittest` (sans `discover -s tests`) | Python seul / `.venv` | **Ran 223 tests — OK (skipped=43)** / **OK** (en v1.2.0 : 1 erreur, ANO-AUDIT-001, §3) |

Répartition (comptée avec le chargeur `unittest`) : `test_affichage` 20 · `test_architecture` 11 · `test_cli` 35 ·
`test_config` 28 · `test_incidents` 17 · `test_inventory` 22 · `test_logs` 26 · `test_models` 4 · `test_rapports` 6 ·
`test_supervision` 11 · `test_web` 43 = **223** (v1.2.0 : 214).

### 2.2 Les 6 types de tests (support S3 §3 + intégration)

| Type | Définition | Exemple réel |
|---|---|---|
| **Nominal** | cas normal | `test_logs.R2Test.test_t19_success_after_failures` |
| **Limite** | à la frontière | `test_logs.R1Test.test_t18a_exact_window_is_included` (10 min pile) |
| **Erreur** | entrée problématique | `test_inventory.FileErrorsTest.test_t08_invalid_json` |
| **Intégration** | plusieurs modules ensemble | `test_cli.UnseenDataTest.test_expected_results` (jeu inédit complet) |
| **CLI** | programme réel, codes de sortie | `test_cli.RealProcessTest.test_version_flag`, `EndToEndTest.test_unknown_incident_gives_exit_1` |
| **Web** | pages et actions via le client de test Flask | `test_web.AlertesIncidentsTest.test_status_transitions_and_validation` |

### 2.3 Au moins 3 tests par membre (à savoir lancer et expliquer)

| Membre | Nominal | Limite | Erreur | Intégration / CLI |
|---|---|---|---|---|
| **A** | `test_inventory.DemoDataTest.test_t01_json_and_csv_demo_files_give_the_same_valid_machines` | `test_inventory.ValidationTest.test_t05_port_bounds` | `test_config.ConfigValidationTest.test_threshold_boolean_rejected` | `test_cli.ConfigErrorsTest.test_missing_config_gives_clear_error_and_exit_1` |
| **B** | `test_supervision.DemoScenarioTest.test_t09_t10_t11_statuses` | `test_supervision.RulesTest.test_t11b_same_time_contradictory_results_keep_the_worst` | `test_supervision.ScenarioFileTest.test_missing_file_and_invalid_json` | `test_supervision.RulesTest.test_empty_inventory_has_no_division_by_zero` (limite §6) |
| **C** | `test_logs.R2Test.test_t19_success_after_failures` | `test_logs.R1Test.test_t18b_window_exceeded_by_one_second` | `test_logs.ParsingTest.test_t13_malformed_lines_are_counted` | `test_cli.EndToEndTest.test_repeated_analysis_creates_no_duplicate` |
| **D** | `test_incidents.IncidentLifecycleTest.test_t24_valid_transitions_update_date_and_history` | `test_incidents.IncidentLifecycleTest.test_t28_alert_cannot_be_converted_twice` | `test_incidents.PersistenceTest.test_t27b_corrupted_file_is_reported_and_never_overwritten` | `test_cli.EndToEndTest.test_incident_workflow_survives_restart` |

Lancer un seul test : `python -m unittest tests.test_logs.R1Test.test_t18a_exact_window_is_included -v`.

### 2.4 Lire un test : la structure `unittest`

```python
class R1Test(LogTestCase):                       # LogTestCase hérite de unittest.TestCase
    def test_t17_threshold_minus_one_does_not_trigger(self):
        self.assertEqual(self.r1([line(f"08:0{i}:00") for i in range(4)]), [])
```

- `setUp` crée un dossier temporaire, `tearDown` le supprime : chaque test est **indépendant**.
- Les méthodes `test_…` sont découvertes automatiquement ; `assertEqual(obtenu, attendu)`.
- Expérience du support S3 : remplacer `>=` par `>` dans `logs.py` l. 150 → `test_t16a` échoue (seuil exact).
  **Restaurer ensuite.**

### 2.5 Le Sentinel Crash Test (support S3 §5)

Fiche de recette de 10 cas imposés par le support (logs vides, fichier absent, ligne incorrecte, JSON invalide,
ID inexistant, seuil exact / seuil − 1, analyse répétée, redémarrage, rapport, saisie incorrecte), avec le statut
OK / KO / non testé. Résultat consigné dans `docs/sentinel-crash-test.md` : **10/10 OK** (données de démonstration),
puis 9/9 sur données inédites (le cas 10 ne dépend pas des données).

**Attention :** ces passages ont été exécutés par l'assistant IA. Le support demande que **l'équipe** les rejoue :
chaque membre doit refaire au moins les cas de son module et compléter la ligne « Par » du tableau d'historique.

### 2.6 Une anomalie réelle, du symptôme au nouveau test : ANO-DEV-001 (corrigée)

| Étape | Contenu |
|---|---|
| Symptôme | CSV `M02,srv-bdd,192.168.10.20,…` puis `M02,doublon,192.168.10.99,…` : **les deux** M02 rejetées |
| Attendu | garder la 1re occurrence valide, rejeter la seconde en `DUPLICATE_ID` (comme en JSON) |
| Cause | `_records_from_csv` regroupait les lignes par identifiant seul |
| Correction | regroupement par (identifiant, nom, IP, environnement) — `src/inventory.py` l. 100-107 (commit `ec63bef`) |
| Nouveau test | `test_inventory.FileErrorsTest.test_csv_same_id_with_other_attributes_is_a_duplicate` |
| Retest | le test passe ; jeu inédit : M02 conservée, une anomalie `DUPLICATE_ID` (ligne 9) — revérifié le 05/12 |
| Risque restant | une faute de frappe dans le nom d'une même machine crée un « doublon » au lieu d'une erreur |

Détail : `docs/journal-anomalies.md` (l. 164-183).

### 2.7 Anomalies trouvées pendant cet audit (corrigées en v1.2.1)

| Id | Reproduction | Correction | Retest |
|---|---|---|---|
| ANO-AUDIT-001 | `python -m unittest` sans Flask → 1 erreur | `web.create_app` importe Flask à l'appel (§3) | `test_discovery_from_root_works_without_flask` : échec avant, réussi après |
| ANO-AUDIT-002 | port CSV `²` → tout l'inventaire échoue | `isascii() and isdigit()` (fiche 02 §9) | 5 tests : échec avant, réussis après |
| ANO-AUDIT-003 | `INC-ABC` dans `incidents.json` → conversion impossible | format vérifié au chargement → fichier « illisible », jamais modifié (fiche 05 §9) | 3 tests : échec avant, réussis après |

Suite complète après les trois corrections : 223 tests OK avec Flask ; 180 OK + 43 ignorés sans Flask.

## 3. ANO-AUDIT-001 — `python -m unittest` sans Flask

| Champ | Valeur |
|---|---|
| Reproduction | à la racine, avec un Python **sans** Flask : `python -m unittest` (ou `python -m unittest -v`, commande du support S3) |
| Obtenu | `Ran 215 tests … FAILED (errors=1, skipped=40)` : `ImportError: Failed to import test module: web … No module named 'flask'` |
| Cause | sans `-s tests`, la découverte parcourt aussi le paquet `web/` (il contient `__init__.py`) et l'importe |
| Impact | faible : la commande **documentée** (`discover -s tests`, README l. 143, CI) fonctionne ; mais un enseignant qui tape la commande courte sur un PC sans Flask verrait « FAILED » |
| Correction (v1.2.1) | `web/__init__.py` : `create_app` importe Flask **au moment de l'appel**, plus à l'import du paquet. La CLI reste sans dépendance ; une vraie erreur d'import d'un module de test reste signalée (vérifié avec un module volontairement cassé) |
| Test de non-régression | `test_architecture.ArchitectureTest.test_discovery_from_root_works_without_flask` (Flask masqué : 0 erreur de découverte) |
| Résultat | `python -m unittest` : 223 tests, OK (43 ignorés sans Flask) ; `discover -s tests` reste la commande recommandée |

## 4. Check-list

- [ ] Je sais dire ce qu'il y a dans v1.0.0, v1.1.0, v1.2.0 et la v1.2.1 préparée, et laquelle est sur `main`.
- [ ] Je sais restaurer une ancienne version sans toucher à `main`.
- [ ] Je tape **toujours** `python -m unittest discover -s tests -v`.
- [ ] Je sais lancer **un** test et l'expliquer (structure, données, assertion).
- [ ] J'ai rejoué moi-même les cas du Crash Test de mon module.
- [ ] Je sais raconter ANO-DEV-001 en 30 secondes.
