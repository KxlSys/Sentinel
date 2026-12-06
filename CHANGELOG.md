# Journal des modifications

Format inspiré de [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/).
Version actuelle : **1.2.1** (correctifs de robustesse avant soutenance ; la CLI reste l'interface obligatoire).

## [1.2.1] — 2026-12-06 (correctifs de robustesse avant soutenance)

Aucune nouvelle fonctionnalité ; aucune règle métier modifiée. Détail : `docs/journal-anomalies.md`.

### Corrigé
- **ANO-AUDIT-001** — `python -m unittest` lancé depuis la racine échouait sans Flask (import du paquet `web`).
  `web.create_app` importe désormais Flask à l'appel ; la CLI reste sans dépendance. Les vraies erreurs
  d'import de tests restent signalées.
- **ANO-AUDIT-002** — un port écrit « ² » (chiffre Unicode accepté par `str.isdigit()` mais refusé par `int()`)
  arrêtait tout l'inventaire (CLI : « erreur inattendue » ; web : erreur 500 et fichier importé orphelin).
  Seuls les chiffres 0-9 sont acceptés : le service est rejeté avec l'anomalie `INVALID_SERVICE`, les autres
  machines restent chargées. Même garde pour les références d'alerte / d'incident saisies (`--convert ²`) ;
  l'import web supprime le fichier si une validation échoue de façon imprévue.
- **ANO-AUDIT-003** — un identifiant d'incident mal formé (`INC-ABC`) dans `incidents.json` faisait échouer la
  création suivante. Le fichier est désormais signalé illisible au chargement (format attendu `INC-<chiffres>`) :
  rien n'est supprimé, écrasé ni renuméroté ; CLI : message clair et code 1 ; web : page d'erreur 400.

### Tests
- 9 tests de non-régression : **223 tests** (avec Flask : 223 réussis ; sans Flask : 180 réussis, 43 ignorés),
  avec `python -m unittest` comme avec `python -m unittest discover -s tests` ; Crash Test 10/10,
  contrôles de qualification 28/28, contrôles de livraison 32/32, CI 12/12.

### Documentation
- Soutenance (`docs/soutenance.md`, PowerPoint) : diapositive 3 partagée entre les membres A (inventaire) et
  B (supervision) ; nombres de tests mis à jour. README : macOS indiqué comme non vérifié.
- Fiches de préparation `docs/preparation-soutenance/` alignées sur la v1.2.1.

## [1.2.0] — 2026-12-01 (Interactive Web Edition)

### Ajouté
- **Sources de données** : import sécurisé depuis le navigateur (zone de dépôt + sélecteur de fichier) d'un
  inventaire CSV / JSON, d'un scénario JSON ou d'un journal SSH `.log` / `.txt` ; contrôle du type, de
  l'extension, de la taille (1 Mio), de l'encodage ; enregistrement sous un nom généré dans
  `out/web/imports/` ; validation par le moteur (erreur bloquante → rejet et suppression ; anomalies
  partielles → listées) ; fiche détaillée avec aperçu ; activation explicite, impossible pour un fichier rejeté.
- **Jeux de données** : sélecteur dans l'en-tête (démonstration, inédites, importées) ; jeu actif toujours
  affiché ; résultats isolés par jeu (`out/web/jeux/<jeu>/`) ; réglages R1 / R2 propres à chaque jeu.
- **Supervision et analyse à la demande** : exécutions horodatées et enregistrées, « dernière exécution »,
  repérage des résultats **obsolètes** (fichier d'entrée ou seuils modifiés) ; analyse puis enregistrement
  des alertes en deux temps (enregistrement refusé si l'analyse est obsolète).
- **Tableau de bord** : 6 indicateurs, jeu actif, dernières exécutions, **actions rapides** (importer,
  superviser, analyser, rapports, tout actualiser) avec actualisation ciblée des zones sans rechargement.
- **Historique** des 50 dernières opérations (succès / échec, résultat réel) ; graphiques d'évolution SVG
  calculés uniquement à partir des résultats enregistrés, avec états vides explicites.
- Recherche et filtres : alertes (texte, règle, gravité, avec / sans incident), incidents (texte, statut),
  supervision (statut, machine), événements SSH (IP, compte, résultat).
- Confirmations avant les actions importantes, boutons « en cours », messages clairs ; JavaScript natif
  facultatif (tout fonctionne aussi sans JavaScript).
- `exemples_import/` : troisième jeu fictif (« site annexe ») et un fichier volontairement invalide.
- `docs/guide-utilisateur-web.md` ; procédure de déploiement v1.2 pour Muse IA (`docs/deploiement-web.md`) ;
  captures réelles et journaux de la démonstration en 15 étapes (`docs/captures/web-v12/`).
- 25 tests web supplémentaires (40 au total, **214** pour le projet) : imports valides / invalides / trop
  volumineux / binaires, CSRF, traversée de chemin, échappement, changement et isolation des jeux, KPI,
  horodatage, obsolescence, historique (50, succès / échec, écritures concurrentes), créations d'incidents
  concurrentes, persistance après redémarrage, reprise v1.1, `data/` inchangé, affichage mobile.

### Modifié
- Écritures web sérialisées par un verrou (plusieurs fils waitress) ; limite de requête de 16 Kio conservée,
  sauf la route d'import (1 Mio + enveloppe).
- Données web v1.1 (`out/web/*.json`) **copiées** une fois dans le jeu de démonstration ; originaux conservés.

### Qualification avant publication
- 214 tests réussis (sans Flask : 174 réussis, 40 ignorés) ; CI 6/6 (Ubuntu et Windows, Python 3.11 à 3.13).
- Démonstration en 15 étapes dans Chrome avec redémarrage réel du serveur : 15/15, aucune erreur JS ni CSP.
- 32 contrôles de livraison (migration v1.1 répétée, isolation, obsolescence, imports, persistance, liens et
  boutons, libellés de formulaires, performance, sauvegarde / restauration) : voir `docs/audit-v1.2.md`.
- OSV : aucune vulnérabilité connue sur les 8 paquets installés.

### Inchangé
- Moteur `src/` et ligne de commande : aucune modification fonctionnelle (seul le numéro de version change) ;
  dossiers `data/` et `donnees_inedites/` intacts ; règles R1 / R2 et cycle OPEN → IN_PROGRESS → RESOLVED.

## [1.1.0] — 2026-11-30 (Web Edition)

### Ajouté
- Interface web facultative (`web/`, Flask + Jinja2, servie par waitress) : tableau de bord, inventaire,
  supervision, analyse SSH, alertes, incidents (détail, historique, changement de statut), rapports
  (génération, téléchargement), paramètres R1 / R2. Réutilise le moteur `src/` sans le modifier.
- Thème sombre et cyan, menu latéral, icônes SVG, cartes, graphiques SVG générés côté serveur, affichage
  adapté aux smartphones ; aucune bibliothèque JavaScript ni ressource externe.
- Sécurité : jeton CSRF sur toutes les actions, validation des formulaires et identifiants, en-têtes
  (CSP stricte, `X-Frame-Options`, `nosniff`), téléchargement limité aux trois rapports.
- Données web isolées dans `out/web/` (`config.web.json`) ; réglages R1 / R2 web dans
  `out/web/parametres.json`, validés par le même contrôle que `config.json`.
- `requirements.txt`, `wsgi.py`, `docs/deploiement-web.md`, captures réelles `docs/captures/web/`.
- 15 tests web (189 au total) ; la CI exécute les tests sans puis avec les dépendances web.

### Qualification avant publication
- Dépendances vérifiées dans la base OSV : Flask 3.1.0 présentait CVE-2025-47278 et CVE-2026-27205 →
  **Flask 3.1.3** (correctifs, même branche 3.1) ; aucune vulnérabilité connue sur les 8 paquets installés.
- Pages d'erreur Sentinel en français pour toutes les erreurs HTTP (400, 403, 404, 405…) et page 500
  générique sans détail technique.
- Menu mobile : un appui en dehors du menu le referme (le menu ouvert recouvrait son bouton) ; contour de
  focus visible sur le bouton de menu.
- Contrastes vérifiés : tous les couples texte / fond respectent WCAG AA (≥ 4,5:1).

### Inchangé
- Ligne de commande et moteur : aucune modification fonctionnelle ; sans Flask, les 174 tests de la v1.0.0
  passent et les tests web sont ignorés.

## [1.0.0] — 2026-11-30

Première version livrée : les six fonctionnalités obligatoires du cahier des charges (F1 à F6).

### Qualification
- 174 tests automatisés, tous réussis (Windows 11 / Python 3.13 en local ; CI Ubuntu et Windows, Python 3.11 à 3.13).
- Sentinel Crash Test 10 / 10 ; recette sur données inédites (`donnees_inedites/`) sans modification du code.
- Fondations (PR #1) et fonctionnalités (PR #2) fusionnées dans `main` par merge commit.

### Modifié
- Version `1.0.0.dev0` → `1.0.0`.
- Les deux tests « NON IMPLÉMENTÉ », ignorés depuis que toutes les commandes existent, sont remplacés par un test
  qui vérifie ce mécanisme (code de sortie 3) en retirant temporairement un traitement.
- README présenté pour GitHub (badges, fonctionnalités, captures) ; captures régénérées avec la version 1.0.0.

### Ajouté
- `docs/guide-etudiant.md` : lancer, expliquer son module, montrer un test, modifier un seuil.
- Support de soutenance `docs/soutenance/ASSR-Sentinel-Soutenance.pptx` (6 diapositives, notes de présentation).

## Historique de développement (1.0.0.dev0)

### Finalisation, 2026-11-30

- Présentation : grande bannière, mode simulation, ERROR en orange, gravités colorées, compteurs alignés,
  messages [OK] ; variable `FORCE_COLOR` ; captures réelles dans `docs/captures/`.
- Jeu de données inédit `donnees_inedites/` (issu des données d'un membre de l'équipe), test T31.
- Corrigé ANO-DEV-001 : en CSV, un identifiant en double rejetait aussi la machine valide.
- 175 tests ; documentation finale ; contenu de la soutenance (`docs/soutenance.md`).

### Implémentation complète (`feature/core`), 2026-11-30

#### Ajouté
- F1 `inventory.py` : inventaire JSON / CSV, validation, anomalies, filtre par environnement.
- F2 `supervision.py` : scénarios JSON, résultat le plus récent, conflits, bilans.
- F3 `logs.py` : formats syslog et ISO 8601, déduplication, statistiques, top 3, règles R1 et R2.
- F4 / F5 `incidents.py` : alertes sans doublon, incidents et transitions, historique, sauvegarde JSON atomique.
- F5 `rapports.py` : exports CSV, JSON, TXT et résumé console.
- `commandes.py` : les 5 traitements (tableaux, couleurs, sous-menu des incidents) ; commande `incidents`
  avec `--show`, `--convert`, `--status`, `--comment`.
- 80 tests métier (166 au total), documentation technique, Crash Test exécuté, rapports exemples.

#### Modifié
- `load_scenarios` renvoie aussi les anomalies des entrées invalides ; `build_text_summary` accepte une limite d'affichage.
- README et documentation simplifiés.

### P0-GATE (qualification finale des fondations), 2026-11-30

#### Ajouté
- INT-20 : `display.max_anomalies` (facultatif, 20 par défaut) et `affichage.format_anomalies()`
  (total, affichées, non affichées toujours indiqués).
- `LogParseResult.ignored_lines` (lignes `Invalid user …` reconnues mais non comptées comme échecs).
- Zones par lot dans `main.py` et fiches de mission `docs/missions/` (développement parallèle, INT-22).
- Spécification des journaux SSH (INT-21) et lignes de démonstration associées dans `data/ssh.log`.
- 18 tests (86 au total), dont 4 de non-régression.

#### Modifié
- Rapprochement des alertes R2 : clé (IP, compte, succès), ancrée sur le succès (INT-15 révisée).
- INT-12 (codes de sortie) et INT-20 / INT-21 rendues définitives.
- Tests de l'interface indépendants de l'état « non implémenté » (ANO-P0-006).

#### Corrigé
- ANO-P0-002 : configuration enregistrée avec BOM UTF-8 refusée.
- ANO-P0-003 : chemin contenant un caractère de contrôle accepté.
- ANO-P0-004 : décalage horaire supérieur à ±14:00 accepté.
- ANO-P0-005 : trace Python brute sur exception imprévue en mode commande.

### P0-FINAL (consolidation), 2026-11-30

#### Ajouté

- Mode **commandes** en complément du menu : `inventory [--environment]`, `supervision`, `analyze`,
  `incidents`, `report` ; option `--no-color` ; code de sortie 3 pour une fonctionnalité non implémentée.
- `src/affichage.py` : bannière, tableaux alignés, statuts, couleurs ANSI facultatives
  (désactivées si sortie redirigée ou `NO_COLOR`).
- Champ `Anomaly.code` (codes d'anomalie stables).
- Tests : présentation, mode commandes, structure (imports sans effet de bord, pas de `print`/`input`
  dans `src/`, bloc `__main__`, noms de modules, cohérence de version), intégration et non-régression
  UTF-8 — **68 tests** (42 auparavant).
- Configuration VS Code portable (`.vscode/launch.json`, `.vscode/settings.json`).
- CI : ajout de Python 3.13, vérification de `--help`.
- Documentation : registre des décisions (CDC / S3 / INT), journal des anomalies, Sentinel Crash Test,
  guide de débogage, guide `demo_assr`, préparation de la soutenance, dossier `docs/exemples/`.

### Modifié — P0-FINAL

- Version `1.0.0` → `1.0.0.dev0` (le logiciel n'est pas encore qualifié).
- Contrats : règles de validation de l'inventaire (rejet machine / service), supervision déterministe
  (ex aequo), stratégie de déduplication et d'identifiants d'alertes approfondie, limites de la persistance.
- `main.py` : correction de l'encodage extraite dans `configure_output_encoding()` et testée.

### Corrigé

- **ANO-P0-001** — sortie console non UTF-8 sous Windows lorsqu'elle est redirigée (corrigé avant le
  premier commit, test de non-régression ajouté en P0-FINAL).

### Ajouté — Phase 0 (FOUNDATION), 2026-11-30

- Structure du dépôt, `pyproject.toml` (aucune dépendance externe), `.editorconfig`, `.gitattributes`, `.gitignore`.
- `src/config.py` : chargement et validation complète de `config.json`.
- `src/models.py`, `src/exceptions.py`, `main.py` (menu).
- Squelettes contractuels de `inventory`, `supervision`, `logs`, `incidents`, `rapports` (non implémentés).
- Données fictives de démonstration avec cas limites, CI GitHub Actions, 42 tests, documentation initiale.
