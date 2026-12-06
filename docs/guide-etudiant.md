# Guide de l'étudiant — maîtriser ASSR Sentinel en 30 minutes

À lire par **chaque membre** avant la soutenance. L'enseignant peut demander à n'importe qui d'expliquer
n'importe quelle partie du code (CDC §12).

## 1. Lancer le logiciel (2 min)

```bash
python main.py                                   # menu (Python 3.11+ ; « python3 » sous Linux)
python main.py analyze                           # une commande directement
python main.py --config donnees_inedites/config.json   # autre jeu de données, sans toucher au code
python -m unittest discover -s tests -v          # 223 tests (sans Flask : 180 + 43 ignorés)
```

Repartir de zéro : supprimer `out/alerts.json` et `out/incidents.json`.

## 2. Le parcours d'une donnée (à savoir raconter)

```text
config.json ─► config.load_config ─► AppConfig (chemins, seuils)
ssh.log ─► logs.parse_files : chaque ligne -> SshEvent (date, IP, compte, SUCCESS/FAILURE), tri par date
        ─► logs.detect_r1 / detect_r2 : Alert
        ─► incidents.merge_alerts + save_alerts : out/alerts.json (sans doublon)
menu 4 ─► incidents.create_incident_from_alert : Incident OPEN ─► change_status ─► out/incidents.json
menu 5 ─► rapports.export_* : supervision.csv, alertes-incidents.json, resume.txt
```

Tout ce qui s'affiche passe par `src/commandes.py` ; les autres modules **renvoient** des données.

## 3. Votre module

| Membre | Fichier | À savoir expliquer | Test à montrer |
|---|---|---|---|
| A | `src/inventory.py` | `_validate` : ordre des contrôles (champs → services → doublon) ; pourquoi un service invalide n'élimine pas toute la machine | `test_t03b_invalid_first_occurrence_does_not_block_the_id` |
| B | `src/supervision.py` | `_choose` : résultat le plus récent, puis le plus défavorable ; service sans résultat = ERROR | `test_t11b_same_time_contradictory_results_keep_the_worst` |
| C | `src/logs.py` | `detect_r1` : fenêtre glissante à deux indices, bornes **incluses** ; `detect_r2` : échecs dans `[succès − M, succès]` | `test_t18a_exact_window_is_included`, `test_t18b_window_exceeded_by_one_second` |
| D | `src/incidents.py`, `src/rapports.py` | `change_status` et `ALLOWED_TRANSITIONS` ; `write_json_atomic` (fichier temporaire puis `os.replace`) | `test_failed_write_keeps_old_file_and_leaves_no_temp_file` |

Lancer un seul test : `python -m unittest tests.test_logs.R1Test.test_t18a_exact_window_is_included -v`

## 4. Expliquer un test (exemple)

`test_t16a_exact_threshold_triggers` crée 5 lignes d'échec (08:00 à 08:04) pour la même IP, avec le seuil 5 :
on **attend une alerte**, parce que la règle est « au moins N » (`>=`). Expérience du support S3 : remplacer
`>=` par `>` dans `detect_r1`, relancer : le test échoue → c'est la preuve qu'il contrôle bien le seuil exact.
Remettre `>=`.

## 5. Expliquer une anomalie corrigée

**ANO-DEV-001** (`docs/journal-anomalies.md`) : dans un inventaire CSV, un identifiant en double faisait aussi
disparaître la machine valide. Cause : regroupement des lignes par identifiant seul. Correction : regroupement
par (identifiant, nom, IP, environnement). Test : `test_csv_same_id_with_other_attributes_is_a_duplicate`.

## 6. Modifier un seuil (démonstration CDC §11)

Dans `config.json`, passer `detection.r1.failure_threshold` de 5 à 7, puis `python main.py analyze` :
`203.0.113.45` (6 échecs) ne déclenche plus R1. Aucun changement de code. Remettre 5.

## 7. Modifications courtes possibles devant l'enseignant

| Demande | Où | Indice |
|---|---|---|
| Ajouter le nombre d'incidents ouverts au rapport | `rapports.build_text_summary` | déjà présent (« dont N ouverts ») : savoir le retrouver |
| Filtrer les alertes par IP | `commandes._alerts_table` ou `run_analyze` | `[a for a in detected if a.ip == ip]` ; ajouter un test |
| Changer le séparateur du CSV exporté | `rapports.export_supervision_csv` | `csv.writer(handle, delimiter=";")` |
| Ajouter une règle R3 (une IP qui essaie plusieurs comptes) | `logs.py` | s'inspirer de `detect_r1` en comptant `len({e.user for e in burst})` |
| Corriger un test qui échoue | `tests/` | lire la **dernière ligne** du message d'erreur d'abord |

Après toute modification : `python -m unittest discover -s tests` doit rester vert.

## 8. Ce qu'il ne faut pas affirmer

- Ne pas dire que la supervision contacte réellement les serveurs : elle est **simulée**.
- Ne pas présenter les rendus SVG comme des captures d'écran en pixels.
- Déclarer honnêtement l'aide de l'IA (`docs/transparence-ia.md`) et compléter **soi-même** le journal d'équipe.
