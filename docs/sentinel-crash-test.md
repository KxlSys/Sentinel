# Sentinel Crash Test

Fiche de recette du support S3 §5. Statuts possibles : **OK** / **KO** / **Non testé**.

Règles :
- Un statut OK ou KO n'est renseigné qu'après une **exécution réelle** couvrant **exactement** le cas.
- Une vérification structurelle (signature, données préparées) ne valide **pas** un cas métier.
- Pour chaque KO : conserver l'entrée, le résultat obtenu et les étapes de reproduction, puis ouvrir
  une fiche dans [`journal-anomalies.md`](journal-anomalies.md).

Dernière mise à jour : 30/11/2026 (P0-FINAL). Les fonctionnalités métier ne sont pas encore implémentées :
**aucun cas du Crash Test ne peut être validé à ce stade.**

## Fiche officielle

| # | Test | Attendu | Obtenu | Statut | Données / commande prévues | Test automatisé prévu |
|---|---|---|---|---|---|---|
| 1 | Logs vides | Aucune alerte | À compléter | Non testé | fichier de 0 octet dans `logs.paths` ; `python main.py analyze` | T14 |
| 2 | Fichier absent | Erreur gérée | À compléter | Non testé | `inventory.path` vers un fichier inexistant ; `python main.py inventory` → message + code 1 | T07 |
| 3 | Ligne incorrecte | Ignorée ou signalée | À compléter | Non testé | 4 lignes malformées de `data/ssh.log` → comptées comme non reconnues | T13 |
| 4 | JSON invalide | Erreur gérée | À compléter | Non testé | inventaire / scénario / incidents tronqués | T08 |
| 5 | ID inexistant | Message approprié | À compléter | Non testé | `INC-9999` dans le menu 4 | T26 |
| 6 | Seuil exact et seuil − 1 | Alerte / aucune alerte | À compléter | Non testé | `198.51.100.99` (5 échecs, fenêtre exacte) / `203.0.113.77` (4 par fenêtre) | T16a, T17, T18a |
| 7 | Analyse répétée | Pas de doublon injustifié | À compléter | Non testé | deux analyses successives de `data/ssh.log` | T22, T28 |
| 8 | Redémarrage | Données sauvegardées retrouvées | À compléter | Non testé | créer un incident, quitter, relancer | T27 |
| 9 | Rapport | Résultats cohérents | À compléter | Non testé | `python main.py report` puis comparaison avec la console | T29, T30 |
| 10 | Saisie incorrecte | Pas de plantage | À compléter | Non testé | voir note ci-dessous | — |

## Éléments déjà vérifiés hors périmètre métier (ne valident pas la fiche)

Ces vérifications portent sur la **configuration** et le **menu**, pas sur les fonctionnalités du Crash Test.
Elles sont indiquées pour information.

| Vérification réelle | Rapport avec la fiche | Test |
|---|---|---|
| `config.json` absent → message clair, code de sortie 1 | proche du cas 2, mais pour la configuration seulement | `test_missing_config_gives_clear_error_and_exit_1` |
| `config.json` invalide → message avec ligne et colonne, code 1 | proche du cas 4, configuration seulement | `test_invalid_json_config_gives_exit_1` |
| Choix de menu invalides (`9`, `abc`, vide) → message, le menu continue | **partie** du cas 10 (la saisie d'identifiants d'incident n'existe pas encore) | `test_invalid_choice_is_reported_and_menu_continues` |
| Fin d'entrée et Ctrl+C → sortie propre | partie du cas 10 | `test_end_of_input_exits_cleanly`, `test_keyboard_interrupt_exits_with_130` |

## Historique des passages

| Date | Commit | Données | Cas OK | Cas KO | Non testés | Par |
|---|---|---|---|---|---|---|
| 30/11/2026 | P0-FINAL | — | 0 | 0 | 10 | (aucun passage : fonctionnalités non implémentées) |
