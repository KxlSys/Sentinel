# Préparation de la soutenance

Cadre (CDC §14, S3 §6) : 20 minutes — 4 min architecture, 8 min démonstration, 6 min questions
individuelles et modification en direct, 2 min bilan. **6 diapositives maximum.** Chaque membre intervient.
La démonstration doit fonctionner sur un **jeu de données différent** de celui du développement.

État au 30/11/2026 : application complète (branche `feature/core`).

## 1. Les dix questions du support S3

### Q1. Où sont chargés les paramètres ? Que se passe-t-il si le fichier est absent ?

| Élément | Contenu |
|---|---|
| Module / fonction | `src/config.py` — `load_config`, `parse_config` ; appel dans `main.main()` |
| Explication | `config.json` est lu une seule fois au démarrage, validé clé par clé, et transformé en `AppConfig`. Les autres modules reçoivent les valeurs en paramètre. Fichier absent ou JSON invalide → `ConfigError` → message sur la sortie d'erreur et code de sortie 1, le menu ne s'affiche pas. |
| Démonstration | `python main.py --config absent.json` puis `echo $?` (bash) ou `$LASTEXITCODE` (PowerShell) |
| Tests | `test_missing_file_raises_config_error`, `test_missing_config_gives_clear_error_and_exit_1` |
| État | **Prêt** |

### Q2. Comment éviter de compter deux fois un même événement ?

| Élément | Contenu |
|---|---|
| Module / fonction | `src/logs.py` — `parse_line` (calcul de `event_id`), `parse_files` (déduplication) |
| Explication | empreinte SHA-256 de la ligne + rang d'occurrence dans son fichier ; une réanalyse produit les mêmes identifiants ; deux lignes identiques dans un même fichier restent deux événements. Limites : `contracts.md` §8.4. |
| Démonstration | analyser deux fois `data/ssh.log` (ou le même fichier listé deux fois dans `logs.paths`) |
| Tests | T22 (et T12 pour la ligne dupliquée légitime de `203.0.113.45`) |
| État | **Prêt** — `logs.event_id`, tests `test_t22_…`, `test_t22c_…` |

### Q3. Montrer le test du seuil exact et expliquer le résultat attendu

| Élément | Contenu |
|---|---|
| Module / fonction | `src/logs.py` — `detect_r1` |
| Explication | N = 5 et M = 10 : 5 échecs de `198.51.100.99` entre 08:30:00 et 08:40:00 → **alerte**, car la fenêtre est inclusive (INT-01) et le seuil est atteint (≥, pas >). Avec 4 échecs (seuil − 1) → aucune alerte. Remplacer `>=` par `>` doit faire échouer le test. |
| Démonstration | `python -m unittest tests.test_logs -v` |
| Tests | T16a (seuil exact), T17 (seuil − 1), T18a (fenêtre exacte), T18b (dépassement) |
| État | **Prêt** — `tests/test_logs.py::R1Test::test_t16a_exact_threshold_triggers` |

### Q4. Comment distinguer un incident ouvert d'un incident résolu ?

| Élément | Contenu |
|---|---|
| Module / fonction | `src/models.py` — `IncidentStatus`, `ALLOWED_TRANSITIONS` ; `src/incidents.py` — `change_status` |
| Explication | champ `status` (OPEN, IN_PROGRESS, RESOLVED) ; seules les transitions OPEN → IN_PROGRESS → RESOLVED sont permises ; l'historique conserve chaque changement avec sa date. |
| Démonstration | menu 4 ou `python main.py incidents` |
| Tests | `test_only_forward_transitions_are_allowed` (table, **fait**) ; T24, T25 (comportement, à faire) |
| État | **Prêt** — `python main.py incidents`, tests T24 / T25 |

### Q5. Que se passe-t-il si le fichier de logs contient une ligne incorrecte ?

| Élément | Contenu |
|---|---|
| Module / fonction | `src/logs.py` — `parse_line` renvoie `None`, `parse_files` crée une anomalie `UNRECOGNIZED_LINE` |
| Explication | la ligne est comptée et listée (fichier + numéro de ligne), jamais supprimée en silence ; l'analyse continue. |
| Démonstration | `data/ssh.log` contient 5 lignes incorrectes (CRON, texte libre, ligne tronquée, date impossible, `message repeated`) et 1 ligne `Invalid user` reconnue mais non comptée comme échec |
| Tests | T13 |
| État | **Prêt** — `python main.py analyze` affiche les 5 lignes non reconnues |

### Q6. Comment les données sont-elles sauvegardées et rechargées ?

| Élément | Contenu |
|---|---|
| Module / fonction | `src/incidents.py` — `save_incidents`, `load_incidents`, `write_json_atomic` |
| Explication | JSON `{"version": 1, "incidents": [...]}` ; écriture dans un fichier temporaire puis `os.replace` (atomique) ; un fichier corrompu n'est jamais écrasé ; une seule instance écrivante. |
| Démonstration | créer un incident, quitter, relancer, le retrouver avec son historique |
| Tests | T27, T28 |
| État | **Prêt** — `incidents.write_json_atomic`, test T27 |

### Q7. Ajouter un filtre par IP à un affichage existant (modification en direct)

| Élément | Contenu |
|---|---|
| Module / fonction | `main.py` (affichage des alertes) + éventuellement une fonction pure de filtrage dans `src/logs.py` ou `src/incidents.py` |
| Explication | ajouter un paramètre (`--ip` en mode commande, ou une saisie dans le menu), filtrer une liste d'`Alert` sur `alert.ip`, valider l'IP saisie avec `inventory.is_valid_ipv4`, ajouter un test. |
| Démonstration | à préparer lorsque l'affichage des alertes existera |
| Tests | à écrire pendant l'entraînement |
| État | **À s'entraîner** (fonctionnalité de base disponible) |

### Q8. Ajouter le nombre d'incidents ouverts au rapport (modification en direct)

| Élément | Contenu |
|---|---|
| Module / fonction | `src/rapports.py` — `build_text_summary` |
| Explication | compter `sum(1 for i in incidents if i.status is IncidentStatus.OPEN)` et ajouter une ligne au résumé ; tester avec 0, 1 et plusieurs incidents. |
| Démonstration | `python main.py report` |
| Tests | à ajouter à T30 |
| État | **À s'entraîner** (fonctionnalité de base disponible) |

### Q9. Modifier un seuil et prouver que la détection change correctement

| Élément | Contenu |
|---|---|
| Module / fonction | `config.json` → `src/config.py` → `RuleConfig` → `src/logs.py` |
| Explication | aucune valeur de seuil dans le code ; passer `detection.r1.failure_threshold` de 5 à 7 : `203.0.113.45` (6 échecs) ne déclenche plus R1. Les alertes déjà enregistrées sont conservées (INT-16) ; l'analyse affiche séparément les alertes détectées et les nouvelles. |
| Démonstration | modifier `config.json`, relancer `python main.py analyze` |
| Tests | `test_changed_threshold_is_taken_into_account` (lecture du seuil, **fait**) ; T21 (détection, à faire) |
| État | **Prêt** — passer `detection.r1.failure_threshold` à 7 : `203.0.113.45` (6 échecs) ne déclenche plus R1 |

### Q10. Expliquer une portion de code produite avec l'aide de l'IA et le test qui la valide

| Élément | Contenu |
|---|---|
| Exemple disponible | `main.configure_output_encoding` (correction ANO-P0-001), produit avec Claude |
| Explication | pourquoi Windows utilise cp1252 pour une sortie redirigée, pourquoi `reconfigure(encoding="utf-8")`, pourquoi `getattr(..., None)` et le `try/except` |
| Test | `test_redirected_output_is_valid_utf8` : vrai processus, sortie capturée en octets, décodage UTF-8 ; il échoue si la correction est retirée (preuve dans `journal-anomalies.md`) |
| État | **Prêt à étudier** — doit être compris et expliqué par un membre, sans lecture du document |

## 2. Parcours d'une donnée (chaque membre doit savoir l'expliquer)

```text
ligne de data/ssh.log
 → logs.parse_line        : SshEvent (date normalisée, IP, compte, type, event_id)
 → logs.parse_files       : tri par date, déduplication, anomalies
 → logs.detect_r1 / r2    : Alert (alert_id stable)
 → incidents.merge_alerts : enregistrée une seule fois dans out/alerts.json
 → incidents.create_incident_from_alert : Incident OPEN dans out/incidents.json
 → rapports.*             : CSV / JSON / TXT + résumé console
```

## 3. Plan des 6 diapositives (proposition)

1. Contexte, équipe et répartition.
2. Architecture (modules, dépendances, contrats).
3. Données et règles (formats, R1/R2, fenêtre inclusive, déduplication).
4. Démonstration (sur données inédites) — diapositive d'appui.
5. Tests et qualité (nombre et catégories, Crash Test, anomalie corrigée).
6. Bilan, limites, usage de l'IA.

## 4. Bilan final à remettre (modèle)

| Rubrique | Contenu |
|---|---|
| Membres de l'équipe | (noms renseignés par les intéressés) |
| Contributions réelles | par membre : modules, PR, tests (vérifiables dans l'historique Git) |
| Anomalie trouvée | ex. ANO-P0-001 ou une anomalie rencontrée pendant les phases 1-3 |
| Correction réalisée | fichier, fonction, commit |
| Résultat du nouveau test | nom du test ; échec avant / réussite après |
| Risque restant | ex. limites de la déduplication, instance unique en écriture |

Vérifier avant la soutenance que **chaque membre** sait : lancer le projet, expliquer une fonction,
montrer et expliquer un test.
