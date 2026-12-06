# Scénario de soutenance - 20 minutes, CLI obligatoire

Ce conducteur respecte la répartition imposée : 4 minutes de présentation et architecture, 8 minutes de démonstration, 6 minutes de questions ou manipulation demandée par le professeur, puis 2 minutes de bilan. Chaque membre intervient environ cinq minutes.

## Avant la séance - préparation hors ligne

1. Utiliser une **copie de démonstration** du dépôt, pas la copie Git qui sera poussée.
2. Vérifier `python --version` (3.11 ou supérieur), puis `python main.py --version` (v1.2.1).
3. Lancer `python -m unittest discover -s tests -v` la veille. La qualification de cette version a donné 223 tests réussis avec les dépendances web disponibles.
4. Dans la copie de démonstration seulement, repartir de `out/inedit/` vide ou inexistant. Ne pas modifier `data/`, `donnees_inedites/` ni le code source officiel.
5. Ouvrir un terminal à la racine, avec police agrandie ; ouvrir l'éditeur sur `src/` et ces documents Markdown en onglets.
6. Préparer une seconde copie sur support local. Aucun réseau, serveur ou Tailscale n'est requis pour la CLI.

Les commandes ci-dessous ont été vérifiées dans une copie neuve de `v1.2.1` avec `donnees_inedites/config.json`. Les chemins de cette configuration écrivent dans `out/inedit/`.

## Chronologie complète

| Temps | Intervenant | Objectif | Support |
|---|---|---|---|
| 0:00-1:00 | A | présenter le but, les contraintes et la CLI | diapositive 1 |
| 1:00-4:00 | A, B, C, D | architecture et responsabilité de chaque module | diapositive 2 |
| 4:00-6:00 | A | inventaire inédit et commande/menu | diapositive 3 |
| 6:00-8:00 | B | supervision simulée et disponibilité | diapositive 3 |
| 8:00-10:00 | C | journaux SSH, R1/R2, déduplication | diapositive 4 |
| 10:00-12:00 | D | incident, persistance et rapports | diapositive 5 |
| 12:00-18:00 | tous | questions, lecture d'un test, manipulation éventuelle demandée | code + tests |
| 18:00-20:00 | A, B, C, D | bilan, limites et transparence IA | diapositive 6 |

## Démonstration CLI - 8 minutes

### Étape 1 - A : inventaire inédit (4:00-6:00)

```powershell
python main.py --config donnees_inedites/config.json --no-color
# Dans le menu : 1, puis 0
python main.py --config donnees_inedites/config.json --no-color inventory --environment production
```

À montrer : le menu existe, mais le mode commande exécute le même traitement. Le jeu inédit donne 4 machines valides, 3 affichées après filtre production et 6 anomalies. Montrer une anomalie `DUPLICATE_ID` et une `INVALID_IP`.

À dire : « Le CSV est regroupé par machine, puis validé avec les mêmes règles que le JSON. Une donnée isolée invalide devient une anomalie ; le programme continue avec les données valides. »

Fichier et fonction : `src/inventory.py`, `load_inventory` puis `_validate`.

Test court :

```powershell
python -m unittest tests.test_inventory.ValidationTest.test_t03b_invalid_first_occurrence_does_not_block_the_id -v
```

### Étape 2 - B : supervision simulée (6:00-8:00)

```powershell
python main.py --config donnees_inedites/config.json --no-color supervision
```

À montrer : 7 services, 3 `UP`, 2 `DOWN`, 2 `ERROR`, disponibilité 43 %. Point d'attention : le conflit de `M03:22` donne `DOWN` à horodatage égal ; `M04:53` absent du scénario devient `ERROR`.

À dire : « Aucun accès réseau n'est réalisé. Les statuts viennent du scénario JSON. Le TCP réel est facultatif et n'est pas implémenté. »

Fichier et fonction : `src/supervision.py`, `run_simulation` et `_choose`.

Test court :

```powershell
python -m unittest tests.test_supervision.RulesTest.test_t11b_same_time_contradictory_results_keep_the_worst -v
```

### Étape 3 - C : journaux SSH, règles et déduplication (8:00-10:00)

```powershell
python main.py --config donnees_inedites/config.json --no-color analyze
python main.py --config donnees_inedites/config.json --no-color analyze
```

À montrer : 25 lignes lues, 21 événements reconnus, 4 lignes non reconnues, 2 alertes à la première exécution : R1 pour `203.0.113.10` et R2 pour le compte `admin` depuis `192.0.2.50`. La seconde exécution indique 0 nouvelle alerte.

À dire : « Les événements sont triés avant les règles. R1 compte les échecs d'une IP dans une fenêtre incluse ; R2 exige la même IP et le même compte avant une réussite. »

Fichier et fonction : `src/logs.py`, `detect_r1`, `detect_r2`, puis `src/incidents.py`, `merge_alerts`.

Test court :

```powershell
python -m unittest tests.test_logs.R1Test.test_t18a_exact_window_is_included -v
```

### Étape 4 - D : incident, historique et rapports (10:00-12:00)

```powershell
python main.py --config donnees_inedites/config.json --no-color incidents
python main.py --config donnees_inedites/config.json --no-color incidents --convert 1
python main.py --config donnees_inedites/config.json --no-color incidents --status 1 IN_PROGRESS --comment "analyse en cours"
python main.py --config donnees_inedites/config.json --no-color incidents --status INC-0001 OPEN
python main.py --config donnees_inedites/config.json --no-color report
```

À montrer : l'alerte n°1 devient `INC-0001` en `OPEN`, puis `IN_PROGRESS`. La tentative de retour vers `OPEN` est refusée avec un code de sortie 1 et n'écrase rien. Le rapport crée `supervision.csv`, `alertes-incidents.json` et `resume.txt` dans `out/inedit/`.

À dire : « La transition est contrôlée avant toute modification. Les sauvegardes JSON sont écrites dans un temporaire puis remplacées atomiquement. »

Fichier et fonction : `src/incidents.py`, `change_status` et `write_json_atomic`; `src/rapports.py`, `export_*`.

Test court :

```powershell
python -m unittest tests.test_incidents.PersistenceTest.test_failed_write_keeps_old_file_and_leaves_no_temp_file -v
```

## Fiches individuelles de démonstration

| Membre | Je présente | Je tape | Je montre | Je prouve par | Question probable |
|---|---|---|---|---|---|
| A | validation et CLI | `... inventory --environment production` | `inventory.load_inventory`, `_validate`, `main.FEATURES` | test doublon valide | Pourquoi ne pas arrêter au premier mauvais service ? |
| B | simulation et calcul | `... supervision` | `run_simulation`, `_choose` | test conflit même date | Est-ce un vrai contrôle réseau ? |
| C | parsing et règles | `... analyze` deux fois | `parse_files`, `detect_r1`, `detect_r2` | test borne incluse | Quelle différence entre R1 et R2 ? |
| D | incident et persistance | `... incidents --convert 1`, puis `report` | `change_status`, `write_json_atomic` | test écriture échouée | Pourquoi passer par un fichier temporaire ? |

Chaque membre doit en outre pouvoir expliquer le rôle des trois autres : le jury peut choisir librement une fonction à ouvrir.

## Questions et manipulation demandée - 6 minutes

- **12:00-16:00 :** environ une minute par membre. Ouvrir immédiatement la fonction ou le test demandé plutôt que réciter.
- **16:00-18:00 :** utiliser l'un des tests ciblés ci-dessus comme preuve. Si le professeur demande une modification, la réaliser exclusivement dans une **copie jetable non versionnée**, jamais dans le dépôt officiel, sans commit ni push. Dire à l'avance que la version v1.2.1 est figée.

Exemples de manipulations sûres à expliquer sans changer le produit officiel :

1. changer temporairement un seuil dans une copie de `donnees_inedites/config.json`, relancer `analyze`, puis supprimer la copie ;
2. faire échouer mentalement ou dans un test isolé une borne inclusive, puis expliquer le test qui protège le comportement ;
3. utiliser un fichier de données fourni par le professeur dans un nouveau dossier avec sa propre configuration.

Ne pas improviser un changement de logique métier, ne pas modifier `main.py` ni `src/`, ne pas committer une manipulation de séance.

## Bilan - 2 minutes

| Intervenant | Message de 30 secondes |
|---|---|
| A | Les entrées JSON/CSV sont validées et la CLI offre le même moteur au menu et aux commandes. |
| B | La supervision obligatoire est une simulation reproductible ; le TCP réel reste une extension hors périmètre. |
| C | Les journaux sont analysés de façon tolérante, triée et contrôlée par des tests de seuil/fenêtre. |
| D | Les alertes deviennent des incidents suivis, persistants et exportables ; l'assistance IA est déclarée, et chacun défend ce qu'il a compris. |

Conclusion commune : le socle obligatoire est démontré hors ligne sur un jeu inédit. L'interface web, les captures et White Devils sont des compléments, pas des dépendances de l'évaluation.

## Plan de secours

| Incident | Réponse |
|---|---|
| Pas de réseau ou White Devils indisponible | Aucun impact : la CLI est locale et hors ligne. |
| Interface web indisponible | Ne pas la dépanner pendant l'oral ; poursuivre la CLI, puis montrer les captures réelles si demandé. |
| Fichier de sortie déjà présent | Utiliser la copie de démonstration et repartir avec `out/inedit/` vierge. |
| Erreur de commande | Lire le message, vérifier le dossier courant et `--config`; ne pas modifier le code pour contourner. |
| Temps insuffisant | Garder les quatre commandes CLI et un test ; retirer la web facultative. |
