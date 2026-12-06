# Questions de soutenance - ASSR Sentinel v1.2.1

Mode d'emploi : répondre d'abord en une phrase claire, puis montrer la fonction ou le test demandé. Ne pas inventer. Si une précision manque, dire « je vérifie dans le code » et ouvrir le fichier concerné.

## Questions communes aux quatre membres

| # | Question | Réponse courte attendue | Où vérifier |
|---|---|---|---|
| C1 | Quel est l'objectif de Sentinel ? | Traiter localement un inventaire, un scénario et des journaux SSH pour produire des résultats, alertes, incidents et rapports. | `ASSR-Sentinel-Guide-Commun.md` |
| C2 | Pourquoi découper le projet en modules ? | Chaque module a une responsabilité : données, règle métier, persistance, affichage. Cela facilite lecture et test. | `src/`, `src/models.py` |
| C3 | Quel est le rôle de `config.json` ? | Centraliser les chemins et paramètres validés avant les traitements. | `src/config.py`, `config.json` |
| C4 | Quelle interface est obligatoire ? | La CLI, avec menu et commandes. La web Flask est une extension facultative. | `main.py`, `web/` |
| C5 | Flask est-il nécessaire hors ligne ? | Non. La CLI doit fonctionner avec Python 3.11+ sans Flask. | `main.py`, `web/__init__.py` |
| C6 | Comment la CLI et le menu évitent-ils de dupliquer la logique ? | `FEATURES` et `HANDLERS` envoient les deux modes vers les fonctions `run_*` de `src/commandes.py`. | `main.py` |
| C7 | Quel est le statut du TCP réel ? | C'est une extension facultative non implémentée ; la supervision est simulée par scénario JSON. | `src/config.py`, `src/supervision.py` |
| C8 | Que prouve une suite de tests verte ? | Que les comportements couverts par les tests passent sur les données prévues, pas que tout cas imaginable est traité. | `tests/` |
| C9 | Pourquoi les données sont-elles fictives ? | Pour une démonstration reproductible, sans données personnelles ni accès à une infrastructure réelle. | `data/`, `donnees_inedites/` |
| C10 | Quel rôle ont Git et GitHub ? | Git historise localement ; GitHub héberge, permet la revue et exécute la CI. | `.github/workflows/ci.yml` |
| C11 | Quel rôle a White Devils ? | C'est le déploiement déjà géré par l'équipe ; la soutenance ne doit dépendre ni du serveur ni d'Internet. | documentation de déploiement existante |
| C12 | Comment une erreur est-elle présentée à l'utilisateur ? | Les erreurs prévues lèvent une `SentinelError` et `main.py` affiche un message clair avec code de sortie 1. | `src/exceptions.py`, `main.py` |
| C13 | Quelles sont les limites du projet ? | Pas de TCP réel, pas de cibles réelles, analyse limitée aux formats SSH prévus ; la web est une extension. | `ASSR-Sentinel-Guide-Commun.md` §8 |
| C14 | Quel est le rôle exact de l'IA ? | Assistance documentée dans `docs/transparence-ia.md`, jamais un membre humain de l'équipe. Les étudiants doivent comprendre et défendre ce qu'ils présentent. | `docs/transparence-ia.md` |
| C15 | Que faire devant une question inconnue ? | Expliquer ce qui est certain, ouvrir le code ou le test, et ne pas inventer une fonctionnalité. | méthode de soutenance |

## Membre A - inventaire, configuration et CLI

| # | Question | Réponse courte attendue | Code ou test à montrer |
|---|---|---|---|
| A1 | Comment JSON et CSV utilisent-ils les mêmes règles ? | Chaque format est converti en `records`, puis `_validate` est appelée une seule fois. | `inventory.load_inventory` |
| A2 | Que se passe-t-il avec une IPv4 invalide ? | La machine est rejetée et une anomalie `INVALID_IP` est ajoutée ; les autres enregistrements continuent. | `is_valid_ipv4`, `_validate` |
| A3 | Pourquoi le test de doublon arrive-t-il après les autres validations ? | Une occurrence invalide ne doit pas réserver son identifiant et bloquer une occurrence valide suivante. | `ValidationTest.test_t03b_invalid_first_occurrence_does_not_block_the_id` |
| A4 | Un port 70000 rejette-t-il toute la machine ? | Le service est rejeté ; la machine est conservée si elle a au moins un autre service valide. | `_parse_service`, test des bornes |
| A5 | Pourquoi utiliser `utf-8-sig` ? | Cela accepte un éventuel marqueur BOM présent dans certains exports sans polluer la première colonne. | `load_inventory` |
| A6 | Que garantit la résolution des chemins depuis la configuration ? | Même résultat quel que soit le dossier d'où est lancée la commande. | `config._resolve_path` |
| A7 | Pourquoi refuser `True` comme entier ? | En Python, `bool` est une sous-classe de `int`; sans contrôle, un booléen passerait pour un seuil. | `config._require_int` |
| A8 | Quels sont les codes de sortie utiles ? | 0 succès, 1 erreur métier prévue, 2 arguments invalides, 130 interruption. | en-tête et `main.main` |
| A9 | Que fait `argparse` ? | Il décrit les commandes, options et choix valides avant d'appeler les traitements. | `main.build_parser` |
| A10 | Quelle différence entre erreur de fichier et anomalie de donnée ? | Un fichier absent empêche la lecture et lève une erreur ; une entrée invalide est signalée dans les anomalies quand le reste est exploitable. | `load_inventory`, `_validate` |

## Membre B - supervision

| # | Question | Réponse courte attendue | Code ou test à montrer |
|---|---|---|---|
| B1 | Sentinel réalise-t-il un contrôle TCP réel ? | Non : le seul mode accepté est `simulation`; TCP est une extension facultative non réalisée. | `SUPPORTED_SUPERVISION_MODES` |
| B2 | Comment concevriez-vous une extension TCP ? | Avec une connexion limitée dans le temps vers des cibles autorisées, puis création des mêmes `SupervisionResult`; elle ne prouverait que l'acceptation de connexion. | réponse conceptuelle, non implémentée |
| B3 | Quelle est la clé d'un résultat de scénario ? | Le couple `(machine_id, port)` car un même hôte peut avoir plusieurs services. | `run_simulation` |
| B4 | Que devient une entrée de scénario invalide ? | Une anomalie `INVALID_SCENARIO`; les entrées valides restent utilisables. | `load_scenarios` |
| B5 | Quel résultat gagne si plusieurs ciblent le même service ? | Le plus récent; à égalité d'horodatage, le plus grave : ERROR puis DOWN puis UP. | `_choose`, `STATUS_SEVERITY` |
| B6 | Quel statut si le scénario ne mentionne pas un service ? | `ERROR`, avec l'anomalie `MISSING_SCENARIO`. | test `test_t11_service_without_scenario_is_error` |
| B7 | Comment calcule-t-on la disponibilité ? | `UP / total`; si total vaut zéro, on renvoie `None`, affiché `n/a`. | `StatusCounts.availability_rate` |
| B8 | Pourquoi un fuseau par défaut ? | Une date sans fuseau est ambiguë ; on lui donne le fuseau configuré pour comparer les heures correctement. | `_parse_entry` |
| B9 | Qu'est-ce qu'une cible inconnue ? | Une machine ou un port du scénario absent de l'inventaire; le résultat est ignoré et signalé. | `UNKNOWN_TARGET` |
| B10 | Comment montrer que le code ne dépend pas des chiffres du scénario ? | Lancer le jeu inédit avec sa configuration : le résultat change sans toucher à `src/`. | `donnees_inedites/config.json` |

## Membre C - journaux et détection

| # | Question | Réponse courte attendue | Code ou test à montrer |
|---|---|---|---|
| C1 | Quels formats de dates sont reconnus ? | Syslog et ISO 8601 pour les messages `sshd` prévus. | `SYSLOG_LINE`, `ISO_LINE`, `_split` |
| C2 | Que devient une ligne non reconnue ? | Elle est comptée comme anomalie `UNRECOGNIZED_LINE` et l'analyse continue. | `parse_files` |
| C3 | Pourquoi trier les événements à la fin ? | Une règle temporelle ne doit pas dépendre de l'ordre accidentel des lignes ou des fichiers. | fin de `parse_files` |
| C4 | Que détecte R1 ? | Une rafale d'au moins N échecs depuis une même IP dans M minutes. | `detect_r1` |
| C5 | Que détecte R2 ? | Une réussite après assez d'échecs pour le même utilisateur et la même IP dans M minutes. | `detect_r2` |
| C6 | La borne exacte de M minutes compte-t-elle ? | Oui, les fenêtres sont inclusives : la comparaison est `<= window`. | test `test_t18a_exact_window_is_included` |
| C7 | Une seconde après la borne compte-t-elle ? | Non; le test de non-régression vérifie ce cas limite. | test `test_t18b_window_exceeded_by_one_second` |
| C8 | Pourquoi R2 utilise-t-elle `(user, ip)` ? | Pour ne pas associer les échecs d'un compte à la réussite d'un autre ou d'une autre adresse. | `_group(... key=lambda e: (e.user, e.ip))` |
| C9 | Comment les doublons d'événements sont-ils évités ? | Par un `event_id` stable calculé avec le texte de ligne et son rang d'occurrence, mémorisé dans `seen`. | `event_id`, `parse_files` |
| C10 | Comment les alertes sont-elles dédupliquées entre analyses ? | `merge_alerts` compare l'identifiant ou, pour R1, un événement commun de la même IP. | `incidents.merge_alerts` |

## Membre D - incidents et rapports

| # | Question | Réponse courte attendue | Code ou test à montrer |
|---|---|---|---|
| D1 | Pourquoi écrire un fichier temporaire ? | Pour ne remplacer la sauvegarde existante qu'après une écriture complète réussie. | `write_json_atomic` |
| D2 | Quel est le rôle de `os.replace` ? | Remplacer le fichier cible seulement après succès du temporaire ; l'ancien reste intact avant cette étape. | `write_json_atomic` |
| D3 | Comment est créé l'identifiant d'incident ? | `INC-` suivi du prochain numéro disponible, par exemple `INC-0001`. | `create_incident` |
| D4 | Une alerte peut-elle créer deux incidents ? | Non, un `alert_id` déjà lié lève `DuplicateIncidentError`. | `create_incident_from_alert` |
| D5 | Quelle règle contrôle les changements de statut ? | `ALLOWED_TRANSITIONS`, lue avant toute modification. | `change_status`, `models.py` |
| D6 | Pourquoi garder un historique ? | Pour savoir qui a changé quoi, de quel état à quel état, quand et avec quel commentaire. | `StatusChange`, `incident.history` |
| D7 | Que faire si `incidents.json` est illisible ? | Signaler `PersistenceError` et ne jamais l'écraser automatiquement. | `_load_list` |
| D8 | Que contient l'export CSV ? | Une ligne par service supervisé avec statut, port, horaire et détail. | `export_supervision_csv` |
| D9 | Pourquoi un export JSON et un TXT ? | JSON est structuré et réutilisable par un programme ; TXT est un résumé lisible rapidement par un humain. | `export_alerts_incidents_json`, `export_text_summary` |
| D10 | Comment prouver la persistance après redémarrage ? | Sauvegarder, recharger depuis le fichier et exécuter le test de cycle de vie correspondant. | `test_t27_incidents_survive_a_restart` |

## Réponses à ne pas donner

- « Le serveur est interrogé en TCP » : faux pour v1.2.1.
- « Les erreurs sont ignorées » : faux ; elles sont signalées comme anomalies ou exceptions prévues.
- « L'interface web est obligatoire » : faux ; la CLI est obligatoire.
- « L'IA est un membre de l'équipe » : faux ; l'assistance IA est documentée séparément.
- « Les tests garantissent la sécurité de production » : faux ; ils vérifient seulement les cas couverts dans ce projet pédagogique.
