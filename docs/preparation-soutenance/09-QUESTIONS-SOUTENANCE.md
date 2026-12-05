# 09 — Questions de soutenance (10 par membre + 15 communes)

Format : **Oral** = réponse courte à dire en 10-20 secondes · **Détail** = ce qu'il faut avoir compris ·
**Code** = où le montrer · **Exemple** = cas concret. Les questions du support S3 §6 sont reprises dans la partie commune (★).

Conseil : répondre d'abord par l'**oral**, puis **montrer le code** à l'écran. Ne jamais inventer : « je vérifie
dans le code » est une bonne réponse.

---

## A — Inventaire, configuration, CLI

**A1. Comment un fichier CSV devient-il une liste de machines ?**
- Oral : on lit le CSV avec `csv.DictReader`, on regroupe les lignes d'une même machine, puis on valide avec les mêmes règles que le JSON.
- Détail : une ligne = un service ; regroupement par (id, nom, IP, environnement) ; `_validate` commun aux deux formats.
- Code : `src/inventory.py` `_records_from_csv` l. 94-119, `_validate` l. 127.
- Exemple : M01 a 3 lignes (http, https, ssh) dans `donnees_inedites/inventaire.csv` → une `Machine` à 3 services.

**A2. Que se passe-t-il si une machine a une IP invalide ?**
- Oral : elle est rejetée, une anomalie `INVALID_IP` est enregistrée, et le traitement continue.
- Détail : `is_valid_ipv4` utilise `ipaddress.IPv4Address` ; `reject(...)` puis `continue`.
- Code : `inventory.py` l. 147-149 et l. 60-68.
- Exemple : `192.168.300.1` (M05, jeu inédit) → anomalie ligne 10.

**A3. Deux machines ont le même identifiant : laquelle garde-t-on ?**
- Oral : la première occurrence **valide** ; les suivantes sont rejetées en `DUPLICATE_ID`.
- Détail : le contrôle de doublon est fait en dernier ; une 1re occurrence invalide ne « réserve » pas l'identifiant.
- Code : `inventory.py` l. 168-173 ; test `test_t03b_invalid_first_occurrence_does_not_block_the_id`.
- Exemple : M02 ligne 9 du jeu inédit → `DUPLICATE_ID`.

**A4. Un service a le port 70000 : la machine est-elle rejetée ?**
- Oral : seul le service est rejeté ; la machine n'est rejetée que s'il ne lui reste aucun service valide.
- Détail : `_parse_service` renvoie `(None, raison)` ; puis `NO_VALID_SERVICE` si la liste est vide.
- Code : `inventory.py` l. 157-166, 187-189.
- Exemple : M06 (seul service en 70000) → `INVALID_SERVICE` + `NO_VALID_SERVICE`.

**A5. Où sont lus les paramètres et que se passe-t-il si `config.json` est absent ?** ★
- Oral : dans `config.load_config` uniquement ; s'il manque, message « fichier de configuration introuvable » et code de sortie 1.
- Détail : `ConfigError` attrapée dans `main.main`, affichée sur `stderr`.
- Code : `config.py` l. 73-96 ; `main.py` l. 192-196 ; test `test_missing_config_gives_clear_error_and_exit_1`.
- Exemple : `python main.py --config inexistant.json inventory` → code 1.

**A6. Pourquoi les chemins relatifs sont-ils résolus depuis le dossier du fichier de configuration ?**
- Oral : pour obtenir le même résultat quel que soit le dossier d'où l'on lance le programme.
- Code : `config._resolve_path` l. 236-245 ; test `test_works_from_another_working_directory`.
- Exemple : `donnees_inedites/config.json` contient `"inventaire.csv"`, trouvé à côté de lui.

**A7. Pourquoi `_require_int` refuse-t-il explicitement `bool` ?**
- Oral : en Python, `True` est un entier (1) ; sans ce test, `"failure_threshold": true` serait accepté.
- Code : `config.py` l. 219-225 ; test `test_threshold_boolean_rejected`.

**A8. Quels sont les codes de sortie et pourquoi existent-ils ?**
- Oral : 0 succès, 1 erreur prévue (fichier, JSON, identifiant), 2 arguments invalides, 3 non implémenté, 130 Ctrl+C. Ils permettent d'utiliser Sentinel dans un script.
- Code : `main.py` l. 18-19, 38-40 ; `commandes.py` l. 31-32.
- Exemple : `python main.py commande-inconnue` → 2 (argparse).

**A9. Comment le menu et les commandes partagent-ils le même code ?**
- Oral : un catalogue `FEATURES` et un dictionnaire `HANDLERS` de fonctions ; le choix « 3 » et la commande `analyze` appellent `run_analyze`.
- Code : `main.py` l. 54-81 ; test `test_menu_and_commands_share_the_same_catalogue`.

**A10. Comment le programme évite-t-il les plantages non maîtrisés ?**
- Oral : erreurs prévues = `SentinelError` avec message ; tout le reste est attrapé par un filet `except Exception` qui affiche un message sans trace.
- Code : `main.py` l. 157-164 (menu) et 203-212 (commandes).
- Exemple honnête : en v1.2.0, ANO-AUDIT-002 (`²`) était attrapée par ce filet (pas de trace, mais chargement interrompu) ; corrigée en v1.2.1, elle donne maintenant une simple anomalie `INVALID_SERVICE`.

## B — Supervision

**B1. Sentinel fait-il des contrôles TCP réels ?**
- Oral : non. La supervision est simulée, comme l'exige F2 ; le contrôle TCP réel est une extension facultative non réalisée.
- Code : `config.py` l. 29-31 (`SUPPORTED_SUPERVISION_MODES = ("simulation",)`) ; aucun `socket` dans `src/`.

**B2. Comment ferait-on un contrôle TCP réel ?**
- Oral : `socket.create_connection((ip, port), timeout=…)` dans un `with`, `True` si la connexion réussit, `False` sur `OSError` ; uniquement sur des cibles autorisées.
- Détail : ça prouve que le port accepte la connexion, pas que le service fonctionne (support S3 §2). On produirait des `SupervisionResult` : le reste du code ne change pas.

**B3. Quel est le format du scénario ?**
- Oral : un JSON avec une liste `results` ; chaque entrée : `machine_id`, `port`, `timestamp`, `status` (UP/DOWN/ERROR), `detail` facultatif.
- Code : `supervision.py` `_parse_entry` l. 95-116.

**B4. Une entrée du scénario est invalide : que se passe-t-il ?**
- Oral : elle devient une anomalie `INVALID_SCENARIO` ; les autres entrées sont traitées.
- Code : `supervision.py` l. 44-50 (`try/except` dans la boucle).
- Exemple : `"status": "PEUT-ETRE"` (résultat #9 du jeu inédit).

**B5. Il y a plusieurs résultats pour le même service : lequel est retenu ?**
- Oral : le plus récent ; à date égale, le plus défavorable (ERROR > DOWN > UP), avec une anomalie de conflit.
- Code : `supervision.py` `_choose` l. 119-129 ; `STATUS_SEVERITY` l. 23.
- Exemple : M02:22 DOWN 09:00 puis UP 10:00 → UP ; M03:22 UP et DOWN à 10:00 → DOWN.

**B6. Un service n'a aucun résultat dans le scénario ?**
- Oral : il est ERROR, avec l'anomalie `MISSING_SCENARIO`, et les autres services continuent (CDC §6).
- Code : `supervision.py` l. 74-79 ; test `test_t11_service_without_scenario_is_error`.
- Exemple : M04 dns:53.

**B7. Comment est calculée la disponibilité ? Et si l'inventaire est vide ?**
- Oral : services UP / total ; si total = 0, on renvoie `None` (affiché « n/a ») : pas de division par zéro.
- Code : `models.py` `StatusCounts.availability_rate` l. 159-167.
- Exemple : jeu inédit 3/7 = 43 %.

**B8. Pourquoi applique-t-on un fuseau par défaut aux dates ?**
- Oral : une date sans fuseau est ambiguë ; on lui applique celui de la configuration pour que toutes les dates soient comparables.
- Code : `supervision.py` l. 113-114 ; test `test_timestamp_without_timezone_uses_default`.

**B9. Un résultat vise une machine absente de l'inventaire ?**
- Oral : il est ignoré et signalé (`UNKNOWN_TARGET`).
- Code : `supervision.py` l. 60-66.

**B10. Comment prouver que le scénario se remplace sans changer le code ?**
- Oral : on change `supervision.scenario_path` dans la configuration (ou le fichier lui-même) et on relance : le résultat change, le code non.
- Exemple : démonstration `--config donnees_inedites/config.json supervision` ; test `UnseenDataTest.test_expected_results`.

## C — Journaux et détection

**C1. Quels formats de ligne sont reconnus ?**
- Oral : syslog (`Nov 30 10:00:00 hôte sshd[pid]: …`) et ISO 8601 ; messages « Accepted », « Failed » (dont « invalid user ») et « not allowed ».
- Code : `logs.py` l. 28-38 ; `docs/formats-donnees.md` §5.

**C2. Que se passe-t-il si le fichier contient une ligne incorrecte ?** ★
- Oral : elle est comptée comme « non reconnue », listée avec son numéro, et l'analyse continue.
- Code : `logs.py` l. 87-93 ; test `test_t13_malformed_lines_are_counted`.
- Exemple : jeu inédit, lignes 22 à 25 (CRON, texte libre, date `Nov 99 25:00:00`, ligne sans date).

**C3. Comment éviter de compter deux fois le même événement ?** ★
- Oral : chaque événement a une empreinte (SHA-256 de la ligne + son rang) ; une empreinte déjà vue est écartée.
- Détail : deux lignes identiques dans un même fichier ont des rangs différents → gardées.
- Code : `logs.py` `event_id` l. 104-106 ; l. 84-98.

**C4. Pourquoi l'ordre du fichier n'a-t-il pas d'importance ?**
- Oral : les événements sont triés par date avant la détection.
- Code : `logs.py` l. 100 et `_group` l. 241 ; test `test_t15_unordered_lines_give_the_same_alert`.

**C5. Expliquez R1 et sa fenêtre.**
- Oral : au moins N échecs d'une même IP dans une fenêtre de M minutes, bornes incluses ; une alerte par rafale.
- Code : `logs.py` `detect_r1` l. 132-164.
- Exemple : `203.0.113.10` (5 échecs en 4 min 45) → alerte ; `198.51.100.7` (5 échecs étalés sur 31 min) → pas d'alerte.

**C6. Montrez le test du seuil exact et expliquez le résultat attendu.** ★
- Oral : `test_t16a_exact_threshold_triggers` : 5 échecs, seuil 5 → 1 alerte, car on teste `>=`. `test_t17` : 4 échecs → aucune.
- Code : `tests/test_logs.py` l. 111-117 ; `logs.py` l. 150.

**C7. Expliquez R2 et donnez un contre-exemple.**
- Oral : une connexion réussie précédée d'au moins N échecs pour le même compte et la même IP dans les M minutes.
- Exemple : `admin` depuis 192.0.2.50 → alerte ; `alice` (2 échecs, seuil 3) → pas d'alerte.
- Code : `logs.py` `detect_r2` l. 167-190.

**C8. Modifiez un seuil et prouvez que la détection change.** ★
- Oral : je passe `detection.r2.failure_threshold` de 3 à 2 dans `donnees_inedites/config.json` et je relance : `alice` déclenche R2.
- Code : aucune modification ; test `test_t21_threshold_change`. **Remettre 3 ensuite.**

**C9. Une 2e analyse crée-t-elle des alertes en double ?**
- Oral : non : identifiant d'alerte stable + fusion ; pour R1, une rafale qui partage un événement est reconnue.
- Code : `logs._alert_id` l. 247 ; `incidents.merge_alerts` l. 67 et `_same_alert` l. 195.
- Exemple : 2e `analyze` → « nouvelles alertes enregistrées : 0 ».

**C10. Que fait l'analyse d'un fichier vide ?**
- Oral : 0 ligne, 0 événement, aucune alerte, aucune erreur.
- Code : test `test_t14_empty_file` ; le jeu inédit lit `vide.log`.

## D — Incidents et rapports

**D1. Comment distinguez-vous un incident ouvert d'un incident résolu ?** ★
- Oral : par son statut (`IncidentStatus` : OPEN, IN_PROGRESS, RESOLVED), stocké dans le JSON et affiché.
- Code : `models.py` l. 58-63 ; `Incident.status`.

**D2. Quelles transitions sont autorisées et où est-ce défini ?**
- Oral : OPEN → IN_PROGRESS → RESOLVED, rien d'autre ; défini dans une table, `ALLOWED_TRANSITIONS`.
- Code : `models.py` l. 68-72 ; `incidents.change_status` l. 117-130.
- Exemple : IN_PROGRESS → OPEN refusé avec « possible : RESOLVED ».

**D3. Que se passe-t-il avec un identifiant d'incident inconnu ?**
- Oral : erreur métier claire, code 1, aucun incident créé (CDC §6).
- Code : `incidents.get_incident` l. 108-114 ; test `test_t26_unknown_incident_creates_nothing`.

**D4. Pourquoi une alerte ne peut-elle pas donner deux incidents ?**
- Oral : l'incident garde `alert_id` ; une 2e conversion lève `DuplicateIncidentError`.
- Code : `incidents.py` l. 100-105.

**D5. Montrez comment les données sont sauvegardées et rechargées.** ★
- Oral : `save_incidents` écrit un JSON de façon atomique ; `load_incidents` le relit au lancement suivant.
- Code : `incidents.py` l. 31-64, 147-169.
- Exemple : créer INC-0001, passer IN_PROGRESS, relancer, `--show 1`.

**D6. Qu'est-ce qu'une écriture atomique ?**
- Oral : on écrit dans un fichier temporaire puis on le substitue d'un coup avec `os.replace` : jamais de fichier à moitié écrit.
- Code : `incidents.write_json_atomic` l. 31-46.

**D7. Le fichier `incidents.json` est corrompu : que se passe-t-il ?**
- Oral : `PersistenceError` avec un message, et le fichier n'est jamais écrasé.
- Code : `incidents._load_list` l. 175-192 ; test `test_t27b_…`.

**D8. Comment les dates sont-elles stockées en JSON ?**
- Oral : en texte ISO 8601 avec fuseau (`isoformat`), reconverties avec `fromisoformat`.
- Code : `incidents.py` l. 147-169.

**D9. Que contiennent les rapports ?**
- Oral : `supervision.csv` (une ligne par service), `alertes-incidents.json` (résumé + listes), `resume.txt` (services indisponibles, IP suspectes, incidents non résolus, anomalies).
- Code : `rapports.py` l. 18-102 ; `commandes.run_report` l. 294.

**D10. Ajoutez le nombre d'incidents ouverts au rapport.** ★
- Oral : il y est déjà dans le résumé (« dont N ouverts ») et dans le JSON (`incidents_by_status`).
- Code : `rapports.py` l. 39 et 82-84.
- Exemple de modification en direct : exercice D2 (fiche 10).

## Questions communes (15)

**Q1. Présentez l'architecture en 30 secondes.**
- Oral : `main.py` lit les arguments ; `commandes.py` enchaîne charger → traiter → afficher ; 5 modules métier renvoient des données ; `models` et `exceptions` sont communs ; le web réutilise le même moteur.
- Code : schéma fiche 06 ; `tests/test_architecture.py` l. 27-41.

**Q2. Pourquoi aucun `print` dans les modules métier ?**
- Oral : séparer logique et affichage : on teste sans console, et le web réutilise les mêmes fonctions.
- Code : test `test_business_modules_never_print_nor_ask_input`.

**Q3. À quoi sert `if __name__ == "__main__":` ?**
- Oral : à n'exécuter le programme que s'il est lancé directement, pas lorsqu'il est importé (par les tests).
- Code : `main.py` l. 215-217.

**Q4. Qu'est-ce qu'une `dataclass` ? Pourquoi `frozen=True` ?**
- Oral : une classe dont Python écrit le constructeur ; `frozen` interdit la modification après création.
- Code : `models.py` l. 102-119 (`Service`, `Machine`) ; `Incident` non figé car son statut change.

**Q5. Anomalie ou exception : quelle différence dans Sentinel ?**
- Oral : une donnée invalide devient une anomalie et on continue ; un fichier inexploitable ou une action impossible lève une exception métier.
- Code : `models.Anomaly` l. 81 ; `src/exceptions.py`.

**Q6. Quelle dépendance externe utilisez-vous ?**
- Oral : aucune pour la CLI (bibliothèque standard) ; Flask et waitress pour l'extension web, déclarées dans `requirements.txt`.

**Q7. Le programme fonctionne-t-il sans Internet ?**
- Oral : oui, entièrement, CLI comme web local.

**Q8. Combien de tests et comment les lancer ?**
- Oral : 223 (180 moteur et CLI + 43 web) ; `python -m unittest discover -s tests -v` ; sans Flask, les 43 tests web sont ignorés.

**Q9. Quelle anomalie avez-vous trouvée et corrigée ?**
- Oral : ANO-DEV-001, le doublon d'identifiant en CSV : cause, correction (regroupement par 4 champs), test de non-régression. Puis, en v1.2.1, ANO-AUDIT-001 à 003 (tests sans Flask, port `²`, identifiant `INC-ABC`), chacune avec un test en échec avant la correction.
- Code : `inventory.py` l. 100-107 ; `docs/journal-anomalies.md`.

**Q10. Quel risque reste-t-il ?**
- Oral : déduplication imparfaite par nature, supervision seulement simulée, une seule instance qui écrit ; un port écrit en chiffres non latins est désormais refusé.

**Q11. Expliquez une portion de code produite avec l'aide de l'IA et le test qui la valide.** ★
- Oral : (à préparer par chacun) par exemple `detect_r1` et `test_t18a` / `test_t18b`. L'IA a été utilisée et déclarée (`docs/transparence-ia.md`) ; nous avons relu, exécuté et testé.
- Attention : répondre honnêtement sur qui a fait quoi, d'après le journal d'équipe.

**Q12. Ajoutez un filtre par IP à un affichage existant.** ★
- Oral : dans `run_analyze`, filtrer `result.events` par IP avant le top 3 ; ou ajouter `--ip` dans `build_parser`.
- Voir exercice A3 (fiche 10).

**Q13. Le web remplace-t-il la ligne de commande ?**
- Oral : non, c'est l'extension facultative du CDC §15 ; il appelle le même moteur.

**Q14. Que faites-vous si le serveur ou le réseau ne fonctionne pas pendant la soutenance ?**
- Oral : tout se démontre en local : la CLI ne dépend d'aucun réseau, et le web peut tourner sur `127.0.0.1`.
- Voir fiche 12 §6.

**Q15. Comment retrouver la version 1.0.0 ?**
- Oral : par son tag : `git switch --detach v1.0.0` (ou une archive de release), puis `git switch main`.
- Voir fiche 08 §1.5.
