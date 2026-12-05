# 10 — Exercices pratiques (énoncés)

Les corrections sont dans [`11-CORRECTIONS-EXERCICES.md`](11-CORRECTIONS-EXERCICES.md) : **ne l'ouvrez qu'après
avoir cherché** (au moins 15 minutes par exercice).

Règles :
- travailler sur une **branche ou une copie** (`git switch -c exercice/a1` ou un dossier copié), jamais directement sur `main` ;
- après chaque exercice : `python -m unittest discover -s tests -v` doit rester **vert** ;
- annuler ensuite : `git restore .` (ou supprimer la copie). Ces exercices **ne doivent pas** être livrés dans le projet
  sans décision de l'équipe ;
- les exercices « réseau » se font **uniquement** dans un dossier séparé (`demo_assr/`) et sur `127.0.0.1`.

Le CDC §12 prévient : « L'enseignant peut demander en direct une modification courte : ajouter une règle, changer
un format d'export ou corriger un test défaillant. » Ces exercices préparent précisément à cela.

## Membre A

**A1 — Compter par environnement (10 min).** Dans `run_inventory` (`src/commandes.py`), afficher en plus le nombre
de machines valides **par environnement** (ex. « Machines production : 3 », « Machines test : 1 » pour le jeu inédit).
Indice : `collections.Counter`, `key_values`.

**A2 — Écrire un test d'erreur (10 min).** Dans `tests/test_inventory.py`, classe `ValidationTest`, écrire un test qui
vérifie qu'une machine d'IP `10.0.0.256` est rejetée avec le code `INVALID_IP` et qu'une autre machine valide du même
fichier est conservée. Utiliser les aides `self.load(...)`, `machine(...)` et `self.codes(...)`.

**A3 — Filtre par IP (20 min, question S3 §6).** Ajouter une option `--ip ADRESSE` à la commande `analyze` : quand
elle est donnée, le top des IP et les échecs par compte ne portent que sur cette IP (la détection, elle, reste
inchangée). Fichiers : `main.py` (`build_parser`, `options_from_args`), `src/commandes.py` (`RunOptions`, `run_analyze`).

## Membre B

**B1 — Calcul à la main (10 min, sur papier).** Inventaire : machine `W` avec les ports 22 et 80.
Scénario : `W:22 UP 09:00`, `W:22 ERROR 08:00`, `W:80 DOWN 09:00`, `W:80 UP 09:00`, `X:22 UP 09:00`.
Donner pour chaque service le statut retenu, les anomalies produites (codes) et la disponibilité de `W`.
Vérifier ensuite avec un petit script qui appelle `supervision.run_simulation`.

**B2 — Écrire un test limite (10 min).** Dans `tests/test_supervision.py`, écrire un test qui vérifie qu'une machine
avec 3 services (2 UP, 1 DOWN) a un taux de disponibilité de `2/3` (utiliser `assertAlmostEqual`).

**B3 — Principe TCP (15 min, hors projet).** Dans `demo_assr/`, refaire l'exercice du support S3 §2
(`python -m http.server 8765 --bind 127.0.0.1` + `tester_port`). Puis écrire en **5 lignes** comment un mode
`"tcp"` s'intégrerait dans Sentinel sans modifier `run_simulation`. **Ne rien modifier dans Sentinel.**

## Membre C

**C1 — Déroulé R1 à la main (10 min, sur papier).** N = 3, M = 5 minutes. Échecs de l'IP `203.0.113.5` à
10:00:00, 10:02:00, 10:05:00, 10:05:01, 10:20:00, 10:21:00. Combien d'alertes R1 ? Quels échecs dans chacune ?
Quelle est la date de chaque alerte ?

**C2 — Écrire un contre-exemple R2 (10 min).** Dans `tests/test_logs.py`, classe `R2Test`, écrire un test : 4 échecs
de `deploy` depuis `198.51.100.23` puis un succès, avec le seuil 5 → aucune alerte. Puis le même cas avec le seuil 4
→ une alerte.

**C3 — Expérience du support S3 (5 min).** Dans `src/logs.py` ligne 150, remplacer `>=` par `>`. Lancer
`python -m unittest tests.test_logs -v`. Quels tests échouent ? Pourquoi ? **Restaurer** (`git restore src/logs.py`).

## Membre D

**D1 — Écrire un test d'erreur (10 min).** Dans `tests/test_incidents.py`, écrire un test qui vérifie qu'un incident
IN_PROGRESS ne peut pas repasser IN_PROGRESS (`InvalidTransitionError`) et que son historique ne change pas.

**D2 — Enrichir le résumé (10 min, question S3 §6).** Dans `build_text_summary` (`src/rapports.py`), ajouter une
ligne « Incidents résolus : N ». Vérifier que `tests/test_rapports.py` reste vert et ajouter une assertion.

**D3 — Changer un format d'export (15 min, CDC §12).** Ajouter au CSV de supervision une colonne `disponible`
valant `oui` si le statut est UP, `non` sinon. Adapter ou compléter `test_t29_supervision_csv`.

## Exercices communs

**E1 — Ajouter une règle R3 (30 min, CDC §15 et §12).** Écrire dans `src/logs.py` une fonction
`detect_r3(events, rule)` : alerte si une même IP essaie **au moins N comptes différents** (échecs) dans une fenêtre
de M minutes. Une alerte au plus par IP suffit. Écrire un test (5 comptes différents en 4 minutes → 1 alerte ;
4 comptes → aucune). L'intégration dans `config.json` et `run_analyze` n'est pas demandée : expliquer seulement
oralement ce qu'il faudrait modifier.

**E2 — Corriger un test défaillant (10 min).** Un camarade a écrit :
```python
def test_window(self):
    times = ["08:30:00", "08:32:00", "08:35:00", "08:38:00", "08:41:00"]
    self.assertEqual(len(self.r1([line(t) for t in times])), 1)
```
Le test échoue. Le code est-il faux, ou le test ? Corriger ce qui doit l'être et justifier.

**E3 — Rejouer le Crash Test (20 min).** Rejouer les 10 cas de `docs/sentinel-crash-test.md` sur une **copie** de
`donnees_inedites/`, remplir la colonne « Obtenu » avec vos propres sorties, et ajouter une ligne à l'historique des
passages avec votre nom.

**E4 — Le parcours d'une donnée (10 min, oral).** Choisir une ligne de `donnees_inedites/auth.log` et raconter, fichier
par fichier, ce qu'elle devient jusqu'au fichier `resume.txt` (fiche 06 §2). Chronométrer : moins de 90 secondes.
