# Journal des anomalies

Support S3 §5 : pour chaque anomalie, conserver l'entrée, le résultat obtenu, les étapes de
reproduction, la correction et le résultat du test rejoué. Une anomalie corrigée doit être couverte
par un **test de non-régression** (un test qui échouerait si l'anomalie revenait).

## Modèle

```markdown
## ANO-<phase>-<numéro> — <titre court>

| Champ | Valeur |
|---|---|
| Détectée le / par | |
| Environnement | système, version de Python, commit |
| Priorité | haute / moyenne / basse |
| Statut | ouverte / corrigée / vérifiée |

**Symptôme :**
**Étapes de reproduction :**
**Résultat attendu :**
**Résultat obtenu :**
**Cause :**
**Correction :** (fichier, fonction, commit)
**Test de non-régression :** (nom du test, résultat avant / après correction)
**Limites restantes :**
```

---

## ANO-P0-001 — Encodage UTF-8 de la sortie CLI sous Windows

| Champ | Valeur |
|---|---|
| Détectée le / par | 30/11/2026, pendant la Phase 0, par Claude (assistant IA) lors d'un essai manuel du menu |
| Environnement | Windows 11 Pro 10.0.26200, Python 3.13.14, encodage local `cp1252`, mode UTF-8 de Python désactivé |
| Priorité | moyenne (affichage et rapports TXT illisibles pour un outil qui lit de l'UTF-8 ; pas de perte de données) |
| Statut | corrigée et vérifiée (test automatisé) |

**Symptôme.** Lorsque la sortie de `python main.py` est redirigée (tube `|` ou fichier `>`), les
caractères accentués du menu (« Exécuter », « gérer ») apparaissent illisibles (`Ex�cuter`) dans un
terminal ou un programme qui lit de l'UTF-8. Dans une console Windows **non redirigée**, l'affichage
était correct.

**Étapes de reproduction** (Git Bash ou PowerShell, sous Windows, sans `PYTHONUTF8` ni `PYTHONIOENCODING`) :

```bash
printf '0\n' | python main.py > sortie.txt
python -c "open('sortie.txt', encoding='utf-8').read()"
```

**Résultat attendu :** fichier en UTF-8 valide (« é » = octets `C3 A9`).

**Résultat obtenu (avant correction) :** `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xe9`.
Le « é » est écrit sur un seul octet `E9` (encodage cp1252).

**Cause.** Quand la sortie standard n'est pas une console, Python utilise l'encodage local du système
(`locale.getpreferredencoding()` = `cp1252` sous Windows en français). La première version de
`main.py` ne changeait que la gestion des erreurs (`reconfigure(errors="replace")`), pas l'encodage.

**Correction.** Fonction `configure_output_encoding()` dans `main.py`, appelée au démarrage :
`reconfigure(encoding="utf-8", errors="replace")` sur `stdout` et `stderr`. Les flux sans méthode
`reconfigure()` (ex. `io.StringIO` pendant les tests) sont ignorés ; un flux qui refuse le changement
(`OSError` / `ValueError`) garde son encodage sans plantage.

**Historique Git.** La correction a été faite **avant** le premier commit `b67d788` : le code fautif
n'a jamais été commité. En P0-FINAL, la correction a été extraite dans une fonction testable et les
tests de non-régression ont été ajoutés (commit de consolidation).

**Test de non-régression.**

| Test (`tests/test_cli.py`) | Ce qu'il vérifie |
|---|---|
| `RealProcessTest.test_redirected_output_is_valid_utf8` | lance un vrai processus avec sortie capturée, **sans** variables forçant l'UTF-8, et décode la sortie en UTF-8 |
| `OutputEncodingTest.test_reconfigures_a_cp1252_stream_to_utf8` | un flux cp1252 devient UTF-8 : « é » écrit `C3 A9` |
| `OutputEncodingTest.test_stream_without_reconfigure_is_left_untouched` | pas d'erreur sur un flux sans `reconfigure()` |
| `OutputEncodingTest.test_stream_refusing_reconfigure_does_not_crash` | pas de plantage si `reconfigure()` échoue |

**Preuves conservées (exécution du 30/11/2026, Windows 11, Python 3.13.14).** Dans une **copie
temporaire isolée** du projet (la branche n'a pas été modifiée) :

| Version de `main.py` | Octets écrits pour « Exé » | UTF-8 valide ? | Test de non-régression |
|---|---|---|---|
| ancienne (`reconfigure(errors="replace")`) | `45 78 E9` | non : `UnicodeDecodeError … byte 0xe9` | **échoue** (`FAILED (errors=1)`) |
| corrigée | `45 78 C3 A9` | oui | **réussit** (`OK`) |

**Commande de vérification :**

```bash
python -m unittest tests.test_cli.RealProcessTest tests.test_cli.OutputEncodingTest -v
```

**Limites restantes.**
- Sous Linux et macOS, l'encodage local est en général déjà UTF-8 : le test y réussit même sans la correction (il ne détecte la régression que sous Windows, d'où la CI Windows).
- Une ancienne console Windows dont la police ne contient pas un caractère peut encore afficher un symbole de remplacement : c'est une limite d'affichage, pas d'encodage.
- Les fichiers de rapports (Phase 3) devront être ouverts explicitement avec `encoding="utf-8"` : la correction ne concerne que la sortie console.

---

## Anomalies détectées lors de l'audit P0-GATE (30/11/2026)

Détectées par Claude (assistant IA) en sondant volontairement des entrées limites sur le commit `fe10771`
(Windows 11, Python 3.13.14). Pour ANO-P0-002 à 005, le test de non-régression a été exécuté **sur une copie isolée
où la correction était retirée** : il échoue sans la correction et réussit avec.

| Réf. | Titre | Priorité | Test de non-régression | Sans correction | Avec |
|---|---|---|---|---|---|
| ANO-P0-002 | Configuration avec BOM UTF-8 refusée | haute | `test_config.LoadConfigFileTest.test_file_with_utf8_bom_is_accepted` | ERROR | OK |
| ANO-P0-003 | Chemin contenant un caractère NUL accepté | basse | `test_config.ConfigValidationTest.test_path_with_control_character_rejected` | FAIL | OK |
| ANO-P0-004 | Fuseau `+14:30` accepté | basse | `test_config.TimezoneTest.test_offset_limits` | FAIL | OK |
| ANO-P0-005 | Trace Python brute en mode commande | moyenne | `test_cli.CommandModeTest.test_unexpected_error_in_command_mode_does_not_crash` | ERROR | OK |
| ANO-P0-006 | Tests de l'interface liés à l'état « non implémenté » | moyenne | `test_cli.py` (version corrigée) | 4 FAIL | 25 OK |

### ANO-P0-002 — Configuration enregistrée avec BOM refusée

- **Symptôme :** `Erreur de configuration : JSON invalide … (ligne 1, colonne 1)` pour un `config.json` valide.
- **Reproduction :** ouvrir `config.json` avec le Bloc-notes d'anciennes versions de Windows ou l'écrire avec
  PowerShell 5 (`Out-File -Encoding utf8`), qui ajoutent les octets `EF BB BF` en tête ; lancer `python main.py`.
- **Attendu :** configuration acceptée. **Obtenu :** refus, code de sortie 1.
- **Cause :** lecture en `utf-8`, qui conserve le caractère BOM (`﻿`) ; `json.loads` le refuse.
- **Correction :** `src/config.py`, lecture en `utf-8-sig` (accepte les deux variantes). Décision INT-23 : tous
  les fichiers d'entrée des lots A à D doivent être lus de la même façon.
- **Risque évité :** lors de la recette, l'enseignant modifie un seuil dans `config.json` (CDC §11).

### ANO-P0-003 — Chemin contenant un caractère de contrôle

- **Symptôme :** `"inventory": {"path": "data/inv\u0000.json"}` était accepté par la validation ; l'ouverture du
  fichier aurait ensuite échoué avec `ValueError: embedded null character`, non prévue par les modules.
- **Correction :** `_resolve_path` refuse tout caractère de code < 32 avec un message nommant la clé.

### ANO-P0-004 — Décalage horaire hors limites

- **Symptôme :** `"+14:30"` (et toute valeur entre `+14:01` et `+14:59`) était accepté.
- **Correction :** décalage total limité à 14 h (`MAX_UTC_OFFSET_MINUTES`).

### ANO-P0-005 — Trace Python brute en mode commande

- **Symptôme :** une exception imprévue levée par un traitement en mode commande (`python main.py analyze`)
  affichait une trace Python complète ; le menu, lui, avait déjà un filet de sécurité. Le CDC (F6) demande
  d'éviter les plantages non maîtrisés.
- **Reproduction :** enregistrer un traitement qui lève `ZeroDivisionError` dans `HANDLERS["analyze"]`, lancer la commande.
- **Correction :** `main.main()` intercepte toute exception restante : message `Erreur inattendue (<type>) : …`
  sur la sortie d'erreur et code 1. Ctrl+C pendant le chargement de la configuration est désormais aussi géré (code 130).
- **Limite :** la trace complète n'est plus affichée ; pour déboguer, lancer sous le débogueur (voir `guide-debug-python.md`).

### ANO-P0-006 — Tests de l'interface dépendants de l'état « non implémenté »

- **Symptôme :** plusieurs tests de `tests/test_cli.py` exigeaient le code 3 ou le texte « NON IMPLÉMENTÉ » pour
  **toutes** les commandes. Dès qu'un lot aurait implémenté sa commande, ces tests auraient échoué et
  **chaque lot** aurait dû modifier `test_cli.py` : conflits de fusion assurés entre les quatre branches.
- **Correction :** ces tests ne portent plus que sur les commandes encore non implémentées ; quand toutes le sont,
  ils sont **ignorés** (`skipTest`), jamais « réussis à vide ». Les autres tests utilisent des traitements de test
  temporaires (`mock.patch.dict(HANDLERS, …)`) ou des comportements stables (menu, `--version`).
- **Vérification :** les tests restent verts lorsqu'un traitement est enregistré
  (`test_registered_handler_receives_options_and_its_code_is_returned`).
- **Précision (ajoutée après P0-GATE).** Le rapport P0-GATE indiquait cinq corrections vérifiées par retrait du
  correctif ; c'était inexact : seules ANO-P0-002 à 005 l'avaient été. Pour ANO-P0-006, une preuve avant / après a
  été produite **ensuite**, le 30/11/2026 : dans une copie isolée où un lot enregistre la commande `inventory`,
  l'ancien `test_cli.py` (`fe10771`) donne **4 échecs** et le nouveau (`598df77`) **25 réussites**.
  L'implémentation complète de `feature/core` l'a confirmé : les cinq commandes ont été branchées sans modifier ces tests.

---

## ANO-DEV-001 — Doublon d'identifiant en CSV : la machine valide était aussi rejetée

| Champ | Valeur |
|---|---|
| Détectée le / par | 30/11/2026, par Claude (assistant IA), en convertissant l'inventaire d'un membre de l'équipe |
| Environnement | Windows 11, Python 3.13.14, branche `feature/core` |
| Priorité | moyenne (une machine valide disparaissait de l'inventaire) |
| Statut | corrigée et vérifiée |

**Symptôme :** dans un inventaire CSV contenant `M02,srv-bdd,192.168.10.20,…` puis `M02,doublon,192.168.10.99,…`,
**les deux** machines `M02` étaient rejetées (anomalie `INCONSISTENT_ROWS`), alors que la règle INT-06 impose de
garder la première occurrence valide (comme en JSON).
**Cause :** les lignes CSV étaient regroupées par `machine_id` seul ; un doublon était donc vu comme une
incohérence de la même machine.
**Correction :** `src/inventory.py`, regroupement par (identifiant, nom, IP, environnement) : la seconde `M02`
devient une autre machine, rejetée comme `DUPLICATE_ID`. Le code `INCONSISTENT_ROWS` est supprimé.
**Test de non-régression :** `tests/test_inventory.py::FileErrorsTest::test_csv_same_id_with_other_attributes_is_a_duplicate`
(la première machine est conservée avec ses 2 services ; une seule anomalie `DUPLICATE_ID`).
**Limite :** deux lignes du même identifiant qui diffèrent seulement par une faute de frappe (ex. nom mal
orthographié) sont vues comme un doublon, pas comme une seule machine.

---

## ANO-AUDIT-001 — `python -m unittest` échouait sans Flask

| Champ | Valeur |
|---|---|
| Détectée le / par | 05/12/2026, par Claude (assistant IA), lors de l'audit pédagogique (v1.2.0) |
| Environnement | Windows 11, Python 3.13, sans Flask ; v1.2.0 (`60ff185`) |
| Priorité | basse (la commande documentée `discover -s tests` fonctionnait) |
| Statut | corrigée et vérifiée (v1.2.1) |

**Étapes de reproduction :** sans Flask, depuis la racine : `python -m unittest`.
**Résultat attendu :** tests CLI réussis, tests web ignorés.
**Résultat obtenu :** `Ran 215 tests … FAILED (errors=1, skipped=40)` — `ModuleNotFoundError: No module named 'flask'`
à l'import du paquet `web` (la découverte depuis la racine importe tous les paquets).
**Cause :** `web/__init__.py` importait `create_app`, donc Flask, dès l'import du paquet.
**Correction :** `web/__init__.py` — `create_app` importe Flask au moment de l'appel. Flask reste facultatif
pour la CLI ; une vraie erreur d'import de test reste signalée (vérifié avec un module de test volontairement cassé).
**Test de non-régression :** `tests/test_architecture.py::ArchitectureTest::test_discovery_from_root_works_without_flask`
(Flask masqué : 0 erreur de découverte ; échouait avant la correction).

---

## ANO-AUDIT-002 — Port « ² » : exception au lieu d'une anomalie

| Champ | Valeur |
|---|---|
| Détectée le / par | 05/12/2026, par Claude (assistant IA), lors de l'audit pédagogique (v1.2.0) |
| Environnement | Windows 11, Python 3.13 ; v1.2.0 (`60ff185`) |
| Priorité | moyenne (une seule valeur bloquait tout l'inventaire ; erreur 500 côté web) |
| Statut | corrigée et vérifiée (v1.2.1) |

**Étapes de reproduction :** inventaire CSV avec `m1,web,192.0.2.1,test,ssh,²,3`, puis `python main.py inventory`
(ou import web du fichier) ; ou `python main.py incidents --convert ²`.
**Résultat attendu :** service rejeté (`INVALID_SERVICE`), autres machines chargées ; référence inconnue.
**Résultat obtenu :** `Erreur inattendue (ValueError) : invalid literal for int() with base 10: '²'` ; côté web,
erreur 500 et fichier laissé dans `out/web/imports/fichiers/` sans entrée de registre.
**Cause :** `str.isdigit()` accepte les chiffres Unicode (« ² », « ٣ ») que `int()` refuse ou convertit.
**Correction :** `src/inventory.py::_to_int` et `src/commandes.py` (`_find_alert`, `_incident_id`) : `isascii()`
**et** `isdigit()` — seuls les chiffres 0-9 sont des nombres. `web/imports.py::importer` : en cas d'erreur
imprévue pendant la validation, le fichier est supprimé puis l'erreur est signalée.
**Tests de non-régression :** `tests/test_inventory.py::ValidationTest::test_t05d_port_written_as_text_csv` et
`test_t05e_port_written_as_text_json` (22, 443 valides ; 70000, 0, -1, ², vide, `abc` invalides ; l'autre machine
reste chargée), `tests/test_cli.py::EndToEndTest::test_unicode_digit_reference_gives_clear_error`,
`tests/test_web.py::ImportTest::test_unicode_digit_port_gives_anomaly_not_error_500` et
`test_unexpected_validation_error_leaves_no_orphan_file`. Tous échouaient avant la correction.
**Limite :** un port écrit en chiffres non latins (« ٣ ») est désormais refusé, alors qu'il était accepté.

---

## ANO-AUDIT-003 — Identifiant d'incident mal formé (`INC-ABC`)

| Champ | Valeur |
|---|---|
| Détectée le / par | 05/12/2026, par Claude (assistant IA), lors de l'audit pédagogique (v1.2.0) |
| Environnement | Windows 11, Python 3.13 ; v1.2.0 (`60ff185`) |
| Priorité | moyenne (fichier modifié à la main ou corrompu) |
| Statut | corrigée et vérifiée (v1.2.1) |

**Étapes de reproduction :** créer un incident, remplacer `INC-0001` par `INC-ABC` dans `out/incidents.json`,
puis `python main.py incidents --convert 2`.
**Résultat obtenu :** `Erreur inattendue (ValueError) : invalid literal for int() with base 10: 'ABC'`
(calcul du numéro suivant dans `create_incident`).
**Comportement choisi :** le fichier entier est traité comme **illisible**, exactement comme un JSON corrompu :
message clair, code de sortie 1 (page d'erreur 400 côté web), fichier **jamais** modifié, aucun incident
supprimé, aucun identifiant généré (donc aucun doublon possible). L'utilisateur corrige ou déplace le fichier.
**Correction :** `src/incidents.py::incident_from_dict` vérifie le format `INC-<chiffres 0-9>` ; l'erreur est
transformée en `PersistenceError` par `_load_list` (mécanisme existant).
**Tests de non-régression :** `tests/test_incidents.py::PersistenceTest::test_t27c_malformed_incident_id_is_reported_and_never_overwritten`
(6 identifiants invalides, fichier identique octet pour octet), `tests/test_cli.py::EndToEndTest::test_malformed_incident_id_gives_clear_error_and_keeps_file`,
`tests/test_web.py::ErrorPagesTest::test_malformed_incident_id_gives_clear_error`. Tous échouaient avant la correction.
