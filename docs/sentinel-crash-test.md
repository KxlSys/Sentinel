# Sentinel Crash Test

Fiche de recette du support S3 §5. Statuts : **OK** / **KO** / **Non testé**.
Un statut n'est renseigné qu'après une **exécution réelle** du programme.

**Passage du 30/11/2026** — branche `feature/core`, Windows 11, Python 3.13.14, données de démonstration
copiées dans un dossier temporaire, commandes `python main.py --config <copie>/config.json …`.
Exécuté par Claude (assistant IA) ; **à rejouer par l'équipe** (en particulier sur des données inédites).

| # | Test | Attendu | Obtenu | Statut | Test automatisé |
|---|---|---|---|---|---|
| 1 | Logs vides | Aucune alerte | `analyze` sur un `ssh.log` de 0 octet : « Lignes lues : 0 … Alertes détectées dans cette analyse : 0 », code 0 | **OK** | `test_t14_empty_file`, `test_empty_log_gives_no_alert` |
| 2 | Fichier absent | Erreur gérée | `inventory` sans `inventory.json` : « Erreur : fichier d'inventaire introuvable : … », code 1 | **OK** | `test_t07_missing_file`, `test_missing_inventory_gives_exit_1` |
| 3 | Ligne incorrecte | Ignorée ou signalée | `analyze` : 41 lignes, 34 événements, **5 non reconnues listées** avec leur numéro de ligne | **OK** | `test_t13_malformed_lines_are_counted` |
| 4 | JSON invalide | Erreur gérée | `supervision` avec `scenarios.json` tronqué : « Erreur : JSON invalide … (ligne 2, colonne 1) », code 1 | **OK** | `test_t08_invalid_json`, `test_missing_file_and_invalid_json` |
| 5 | ID inexistant | Message approprié | `incidents --show INC-9999` : « Erreur : incident inconnu : INC-9999 », code 1, aucun incident créé | **OK** | `test_t26_unknown_incident_creates_nothing` |
| 6 | Seuil exact et seuil − 1 | Alerte / aucune alerte | `198.51.100.99` (5 échecs en 10 min pile) : alerte R1 ; `203.0.113.77` (4 échecs par fenêtre) : aucune alerte | **OK** | `test_t16a_…`, `test_t17_…`, `test_t18a_…`, `test_t18b_…` |
| 7 | Analyse répétée | Pas de doublon injustifié | 2e `analyze` : « nouvelles alertes enregistrées : 0 — total enregistré : 4 » ; reconvertir la même alerte : refusé | **OK** | `test_repeated_analysis_creates_no_duplicate`, `test_t28_…` |
| 8 | Redémarrage | Données sauvegardées retrouvées | incident créé et passé IN_PROGRESS, puis nouvelle exécution : `INC-0001 IN_PROGRESS` relu avec son historique | **OK** | `test_t27_…`, `test_incident_workflow_survives_restart` |
| 9 | Rapport | Résultats cohérents | `report` : « 3 sur 7 services » (= 2 DOWN + 1 ERROR de la supervision), CSV de 7 lignes + en-tête, 13 anomalies = 6 + 2 + 5 | **OK** | `test_t29_…`, `test_t30_…`, `test_report_creates_three_files` |
| 10 | Saisie incorrecte | Pas de plantage | menu : `abc`, `9`, vide, `xyz` → « Choix invalide » ; incident `INC-12` → « Erreur : incident inconnu » ; le menu continue, code 0 | **OK** | `test_invalid_choice_…`, `test_interactive_incident_menu_handles_bad_input` |

**Bilan : 10 OK / 0 KO / 0 non testé.**

**Second passage sur données inédites** (`donnees_inedites/`, R2 = 3, fuseau +01:00) : cas 1 (fichier vide dans
la liste), 2 (scénario absent → code 1), 3 (4 lignes non reconnues), 4 (configuration JSON invalide → code 1),
5 (`INC-0009` → code 1), 6 (seuils exacts : 5 échecs R1, 3 échecs R2 ; `alice` à 2 échecs : pas d'alerte),
7 (0 nouvelle alerte), 8 (incident relu avec son historique), 9 (14 anomalies = 6 + 4 + 4) : **tous OK**.
Le cas 10 (saisies au clavier) ne dépend pas des données ; il a été vérifié au premier passage.
Détail : [`../donnees_inedites/README.md`](../donnees_inedites/README.md).

## Historique des passages

| Date | Commit | Données | OK | KO | Non testés | Par |
|---|---|---|---|---|---|---|
| 30/11/2026 | P0 (`598df77`) | — | 0 | 0 | 10 | (fonctionnalités non implémentées) |
| 30/11/2026 | `feature/core` | démonstration | 10 | 0 | 0 | Claude (assistant IA) |
| 30/11/2026 | `feature/core` | **inédites** | 9 | 0 | 1 (cas 10, indépendant des données) | Claude (assistant IA) |
| 05/12/2026 | v1.2.1 préparée (`b8a60e6`) | démonstration, avec et sans Flask | 10 | 0 | 0 | Claude (assistant IA) |
