# 12 — Scénario de démonstration (8 minutes, ligne de commande, données inédites)

CDC §14 : 8 min de démonstration. CDC §11 : le logiciel doit fonctionner sur des données **inconnues**, « sans
adaptation du code source ». Support S3 §6 : « La démonstration doit fonctionner sur un jeu de données différent de
celui utilisé pendant le développement. »

Toutes les sorties ci-dessous ont été **obtenues réellement** le 05/12/2026 (v1.2.0, Windows 11, Python 3.13.14),
sur une copie de `donnees_inedites/`. Les dates « Créé le » dépendent du moment de l'exécution.

## 1. Préparation (la veille et 10 minutes avant)

| Quand | Action | Qui |
|---|---|---|
| Veille | `git switch main && git pull` ; `python main.py --version` → la version présentée (`ASSR Sentinel 1.2.1` si la PR des correctifs est fusionnée, sinon `1.2.0`) | A |
| Veille | `python -m unittest discover -s tests -v` → OK | chacun sur son PC |
| Veille | répétition complète chronométrée (2 fois) | tous |
| Veille | copie du projet sur clé USB **et** sur un 2e PC (secours) | D |
| 10 min avant | supprimer les résultats précédents : dossier `out/inedit/` (jamais `data/` ni `donnees_inedites/`) | A |
| 10 min avant | vérifier `donnees_inedites/config.json` : `detection.r2.failure_threshold` = **3** (`git diff donnees_inedites` doit être vide) | C |
| 10 min avant | terminal ouvert **dans le dossier du projet**, police agrandie ; éditeur ouvert sur `src/` | B |

Les commandes ci-dessous utilisent le mode commandes (plus lisible pour le jury) ; le menu (`python main.py --config
donnees_inedites/config.json` puis 1 à 5) donne les mêmes résultats et doit être montré au moins une fois (CDC §5, F6).

Raccourci utilisé dans ce document : `sen` = `python main.py --config donnees_inedites/config.json`. Soit on tape la
commande en entier, soit on définit le raccourci au début de la séance :
PowerShell `function sen { python main.py --config donnees_inedites/config.json @args }` ;
Bash `alias sen='python main.py --config donnees_inedites/config.json'`.

## 2. Déroulé minuté

### Étape 1 — Membre A (2 min) : inventaire inédit

```bash
python main.py --config donnees_inedites/config.json        # montrer le menu, taper 1, puis 0
python main.py --config donnees_inedites/config.json inventory --environment production
```

Attendu (réel) :
```text
Machines valides      : 4          (M01 srv-web, M02 srv-bdd, M03 pc-test, M04 srv-dns)
Anomalies             : 6
  - [DUPLICATE_ID] inventaire.csv, ligne 9 (M02) : identifiant déjà utilisé : M02
  - [INVALID_IP] inventaire.csv, ligne 10 (M05) : adresse IPv4 invalide : 192.168.300.1
  - [INVALID_SERVICE] inventaire.csv, ligne 11 (M06) : service #1 rejeté : port invalide : 70000 (attendu entre 1 et 65535)
  - [NO_VALID_SERVICE] inventaire.csv, ligne 11 (M06) : aucun service valide : machine rejetée
  - [MISSING_FIELD] inventaire.csv, ligne 12 (M07) : champ(s) manquant(s) ou vide(s) : name
  - [INVALID_ENVIRONMENT] inventaire.csv, ligne 13 (M08) : environnement inconnu : preprod (production ou test)
```
À dire : « Chaque erreur est une anomalie ; le programme continue ; avec le filtre, 3 machines de production. »

### Étape 2 — Membre B (2 min) : supervision simulée

```bash
sen supervision
```
Attendu (réel) : M01 https DOWN (certificat expiré, simulé), M02 mysql ERROR, **M03 ssh DOWN** (conflit),
**M04 dns ERROR** (« aucun résultat dans le scénario ») ; bilan M01 67 %, M02 50 %, M03 0 %, M04 0 % ;
**global 7 services, 3 UP, 2 DOWN, 2 ERROR, 43 %** ; 4 anomalies (`PEUT-ETRE`, port manquant, conflit, absence).
À dire : « Aucun accès réseau : les statuts sont lus dans le scénario JSON. Le contrôle TCP réel est facultatif et
n'est pas réalisé. »

### Étape 3 — Membre C (2 min 30) : analyse SSH, R1/R2, déduplication, seuil

```bash
sen analyze          # 1re fois
sen analyze          # 2e fois
```
Attendu (réel) : 2 fichiers, 25 lignes, **21 événements, 4 lignes non reconnues** ; top 3 : `198.51.100.7` (5),
`203.0.113.10` (5), `192.0.2.50` (3) ; alertes **R1 `203.0.113.10`** (10:04:50) et **R2 `admin` depuis `192.0.2.50`**
(11:06:00). 2e passage : « nouvelles alertes enregistrées : **0** — total enregistré : 2 ».
À dire : « `198.51.100.7` a 5 échecs mais étalés sur 31 minutes : hors fenêtre, pas d'alerte. `alice` a 2 échecs
puis un succès : contre-exemple R2 avec le seuil 3. »

Changement de seuil **sans toucher au code** : ouvrir `donnees_inedites/config.json`, passer
`detection.r2.failure_threshold` de 3 à **2**, enregistrer, puis `sen analyze` → une 3e alerte
**R2 `alice` depuis `192.0.2.60`** (11:12:00). **Remettre 3 immédiatement** (`git restore donnees_inedites/config.json`).

### Étape 4 — Membre D (2 min 30) : incidents, redémarrage, rapports

```bash
sen incidents                                         # alertes sans incident, numérotées
sen incidents --convert 1                             # Incident INC-0001 créé (OPEN) à partir de l'alerte R1-…
sen incidents --status 1 IN_PROGRESS --comment "analyse en cours"
sen incidents --show 1                                # programme relancé : statut + historique retrouvés
sen incidents --status INC-0001 OPEN                  # refusé : « transition IN_PROGRESS -> OPEN interdite (possible : RESOLVED) », code 1
sen incidents --show INC-0099                         # « incident inconnu : INC-0099 », code 1
sen report
```
Attendu (réel) du résumé : « 4 sur 7 services (disponibilité 43%) », IP suspectes `192.0.2.50 : R2` et
`203.0.113.10 : R1`, « Incidents non résolus : 1 (dont 0 ouverts, sur 1 au total) », « Anomalies détectées : 14 »
(6 inventaire + 4 supervision + 4 journaux), puis 3 fichiers : `supervision.csv`, `alertes-incidents.json`, `resume.txt`
(dans `out/inedit/`). Ouvrir `alertes-incidents.json` 10 secondes.

### Étape 5 (pendant les questions) — un test par membre

```bash
python -m unittest tests.test_inventory.ValidationTest.test_t03b_invalid_first_occurrence_does_not_block_the_id -v   # A
python -m unittest tests.test_supervision.RulesTest.test_t11b_same_time_contradictory_results_keep_the_worst -v      # B
python -m unittest tests.test_logs.R1Test.test_t18a_exact_window_is_included -v                                       # C
python -m unittest tests.test_incidents.PersistenceTest.test_failed_write_keeps_old_file_and_leaves_no_temp_file -v  # D
python -m unittest discover -s tests -v                                                                               # tous : 223 tests (v1.2.1)
```

## 3. Cas limites à montrer si le jury le demande

| Demande | Commande | Résultat réel |
|---|---|---|
| Fichier vide | (déjà dans la démo : `vide.log` est dans `logs.paths`) | lu sans erreur |
| Fichier absent | `python main.py --config inexistant.json inventory` | « Erreur de configuration : fichier de configuration introuvable … », code 1 |
| Saisie incorrecte au menu | menu → `abc`, `9`, vide | « Choix invalide … », le menu continue |
| Identifiant inconnu | `sen incidents --show INC-0099` | message clair, code 1 |

## 4. Si l'enseignant fournit ses propres fichiers

1. Créer un dossier (ex. `recette/`) et y copier ses fichiers.
2. Copier `donnees_inedites/config.json` dans `recette/config.json` ; adapter **seulement** les noms de fichiers,
   les seuils fournis, le fuseau (`"UTC"` ou `"+01:00"`) et l'année des journaux syslog (`logs.default_year`).
3. `python main.py --config recette/config.json inventory` puis `supervision`, `analyze`, `incidents`, `report`.
4. Ne **jamais** modifier le code. Une donnée invalide doit apparaître comme anomalie ; si un comportement surprend,
   lire le message, puis la fiche du module concerné.

## 5. Interface web (extension, facultatif, 1 min maximum)

Uniquement s'il reste du temps ou si le jury le demande, **après** la CLI : changer de jeu dans l'en-tête
(« Données inédites »), « Actualiser les résultats », page Historique (`docs/guide-utilisateur-web.md`).
Dire : « C'est une extension facultative qui appelle le même moteur. »

## 6. Plan de secours hors ligne

| Problème | Réponse |
|---|---|
| Pas de réseau, serveur White Devils ou Tailscale indisponible | **Aucun impact sur la démonstration obligatoire** : la CLI tourne en local, sans réseau. |
| Le web distant ne répond pas | web en local : `.venv\Scripts\activate` puis `python wsgi.py` → `http://127.0.0.1:8080` (préparer le `.venv` la veille) ; sinon montrer les captures `docs/captures/web-v12/` |
| Le PC de démonstration ne marche pas | 2e PC ou clé USB avec le projet ; Python 3.11+ suffit pour la CLI (aucun paquet à installer) |
| Une commande échoue | lire le message (il dit quoi et où) ; vérifier le dossier courant et `--config` ; ne pas improviser une modification du code |
| Seuil oublié à 2 | `git restore donnees_inedites/config.json` |

## 7. Check-list juste avant de commencer

- [ ] `python main.py --version` → version présentée (1.2.1 après fusion des correctifs)
- [ ] `out/inedit/` supprimé ; `git status` propre
- [ ] seuil R2 = 3
- [ ] terminal à la racine du projet, police lisible
- [ ] chacun connaît son étape, son test et sa phrase de transition
