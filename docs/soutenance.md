# Soutenance ASSR Sentinel — 6 diapositives

Support PowerPoint : [`soutenance/ASSR-Sentinel-Soutenance.pptx`](soutenance/ASSR-Sentinel-Soutenance.pptx)
(6 diapositives, notes de présentation incluses ; remplacer « Prénom NOM » par les noms réels).

Durée (CDC §14) : 20 min — 4 min architecture (diapos 1-2), 8 min démonstration (diapos 3-5 en appui), 6 min questions et modification en direct,
2 min bilan (diapo 6). **Chaque membre parle (~5 min chacun).** Tous les chiffres ci-dessous viennent de l'exécution réelle du programme
(données `data/` et `donnees_inedites/`, v1.2.1). Images : [`captures/`](captures/).

---

## Diapositive 1 — Le projet et ses objectifs *(Membre A, 1 min — 0:00 à 1:00)*

**ASSR Sentinel** : outil Python en ligne de commande pour un petit parc de serveurs.
- Contrôler la disponibilité des services (supervision **simulée**, sans réseau).
- Repérer les attaques SSH dans les journaux : **R1** force brute, **R2** connexion réussie après des échecs.
- Suivre les incidents (OPEN → IN_PROGRESS → RESOLVED) et produire des rapports CSV, JSON, TXT.
- Contraintes : Python 3.11+, bibliothèque standard uniquement, données fictives, hors ligne.

*Image : `captures/01-accueil.svg`*

## Diapositive 2 — Architecture et équipe *(Tous, 3 min — 45 s par membre, 1:00 à 4:00)*

```text
main.py ─► src/commandes.py ─► inventory · supervision · logs · incidents · rapports
                               └─ models (données) · config · affichage · exceptions
```

| Membre | Module | Fonctions clés |
|---|---|---|
| A | `inventory.py`, `config.py`, `main.py` | `load_inventory`, `load_config` |
| B | `supervision.py` | `load_scenarios`, `run_simulation` |
| C | `logs.py` | `parse_files`, `detect_r1`, `detect_r2` |
| D | `incidents.py`, `rapports.py` | `change_status`, `write_json_atomic`, `export_*` |

Règles : les modules métier **renvoient des données** (aucun `print`) ; seul `commandes.py` affiche ;
tout se règle dans `config.json` ; une donnée invalide devient une **anomalie** sans arrêter le programme.

## Diapositive 3 — Inventaire et supervision *(en appui de la démo : Membre A 2 min, Membre B 2 min — 4:00 à 8:00)*

- **Membre A — inventaire** : démonstration **3 machines valides, 6 anomalies** (doublon, IP `192.0.2.300`,
  port 70000, nom manquant, machine sans service).
- **Membre B — supervision** : **7 services — 4 UP, 2 DOWN, 1 ERROR — disponibilité 57 %**.
- Règles : résultat le plus récent ; à date égale, le pire (ERROR > DOWN > UP) ; service sans résultat = ERROR.

*Images : `captures/02-inventaire.svg`, `captures/03-supervision.svg`*

## Diapositive 4 — Analyse SSH et règles R1 / R2 *(en appui de la démo : Membre C, 2 min — 8:00 à 10:00)*

- `ssh.log` : **41 lignes → 34 événements, 5 lignes non reconnues** (comptées, jamais supprimées).
- Événements **triés par date** : l'ordre du fichier ne change rien.
- **R1** (5 échecs / 10 min, bornes incluses) : 3 IP, dont `198.51.100.99` avec 5 échecs en **10 minutes pile** ;
  `203.0.113.77` (4 échecs par fenêtre) : aucune alerte.
- **R2** (succès après 5 échecs, même compte et IP) : `deploy` ; contre-exemple `alice`.
- Pas de doublon : relancer l'analyse → **0 nouvelle alerte**.

*Image : `captures/04-analyse-ssh.svg`*

## Diapositive 5 — Incidents, rapports et tests *(en appui de la démo : Membre D, 2 min — 10:00 à 12:00)*

- Une alerte → au plus **un** incident ; transitions interdites refusées ; historique daté ; sauvegarde JSON
  atomique, retrouvée après redémarrage.
- Rapports : `supervision.csv`, `alertes-incidents.json`, `resume.txt` (exemples dans `docs/exemples/`).
- **223 tests automatisés**, dont **86 tests métier** : tous réussis avec Flask ; sans Flask, 180 réussis et
  43 ignorés (tests de l'interface web facultative). CI : Ubuntu et Windows, Python 3.11 à 3.13 (12/12 sur push + PR).
- **Sentinel Crash Test : 10 / 10 OK**, rejoué sur un **jeu de données inédit** (autres machines, seuil R2 = 3) ;
  contrôles de qualification **28/28** et contrôles de livraison **32/32**.

*Images : `captures/06-incident-detail.svg`, `captures/07-rapports.svg`*

## Diapositive 6 — Démonstration, bilan et limites *(Tous, 2 min de bilan — 30 s par membre, 18:00 à 20:00 ; après les 6 min de questions)*

- **Bilan** : les 6 fonctionnalités obligatoires fonctionnent, sur des données jamais vues pendant le développement.
- **Anomalies corrigées** : ANO-DEV-001 — un doublon dans un inventaire CSV faisait aussi disparaître la machine
  valide ; ANO-AUDIT-001 à 003 (v1.2.1) — tests sans Flask, port « ² », identifiant `INC-ABC`. Chacune a son
  test de non-régression.
- **Limites** : supervision seulement simulée ; déduplication imparfaite par nature ; une seule instance qui écrit.
- **IA** : outil d'assistance utilisé et déclaré (`docs/transparence-ia.md`) ; chaque membre explique son code.

---

## Scénario de démonstration (8 min, sur les données inédites)

Préparer avant : `out/inedit/` supprimé. Terminal dans le dossier du projet.

| Étape | Qui | Commande | Ce qu'on montre |
|---|---|---|---|
| 1 | A | `python main.py --config donnees_inedites/config.json` puis `1` | menu, 4 machines valides, 6 anomalies dont `preprod` |
| 2 | B | menu `2` | M03 en conflit → DOWN, M04 sans scénario → ERROR, disponibilité 43 % |
| 3 | C | menu `3`, puis `3` à nouveau | 1 alerte R1, 1 alerte R2 (`admin`, seuil 3) ; 2e analyse : 0 nouvelle alerte |
| 4 | C | changer `detection.r2.failure_threshold` de 3 à 2 dans `donnees_inedites/config.json`, menu `3` | `alice` (2 échecs) déclenche maintenant R2 : **seuil modifié sans toucher au code** |
| 5 | D | menu `4` → `2` (convertir l'alerte n°1) → `4` (passer IN_PROGRESS) → `0`, quitter, relancer, menu `4` → `3` | incident retrouvé avec son historique après redémarrage |
| 6 | D | menu `4` → `4` → `INC-0001` → `OPEN` | transition interdite refusée, pas de plantage |
| 7 | D | menu `5` | résumé et 3 fichiers générés |
| 8 | chacun | `python -m unittest tests.test_logs.R1Test.test_t16a_exact_threshold_triggers -v` (ou le test de son module) | expliquer un test en détail |

> Après l'étape 4, remettre le seuil à 3. Prévoir une **copie locale** du projet (clé USB) en cas de problème réseau.

## Test à présenter par chaque membre

| Membre | Test | Ce qu'il prouve |
|---|---|---|
| A | `tests/test_inventory.py::ValidationTest::test_t03b_invalid_first_occurrence_does_not_block_the_id` | doublon : on garde la 1re occurrence **valide** |
| B | `tests/test_supervision.py::RulesTest::test_t11b_same_time_contradictory_results_keep_the_worst` | conflit → statut le plus défavorable |
| C | `tests/test_logs.py::R1Test::test_t18a_exact_window_is_included` et `test_t18b_…` | fenêtre inclusive, à la seconde près |
| D | `tests/test_incidents.py::PersistenceTest::test_failed_write_keeps_old_file_and_leaves_no_temp_file` | sauvegarde atomique |

Questions de préparation détaillées : [`preparation-soutenance.md`](preparation-soutenance.md).
