# Lot C — P3 DETECTION

**Membre C** · branche `feature/ssh-detection`

## Objectif

Analyser les journaux SSH (CDC F3) : événements, lignes non reconnues, statistiques, top 3, règles R1 et R2,
déduplication ; depuis le menu (choix 3) et la commande `python main.py analyze`.

## Périmètre

| À faire | Référence |
|---|---|
| `parse_line` : horodatages syslog (jour sur un chiffre compris) et ISO 8601 ; messages M1 à M5 ; IPv4 / IPv6 | `formats-donnees.md` §5, INT-21 |
| `parse_files` : plusieurs fichiers, `LogFileError`, lignes non reconnues (`UNRECOGNIZED_LINE`), `ignored_lines`, fichier vide, BOM | `contracts.md` §4 |
| `event_id` = SHA-256(ligne normalisée + `#` + rang d'occurrence dans le fichier) ; déduplication | `contracts.md` §8.4, INT-14 |
| Tri par horodatage (ordre du fichier jamais utilisé) | `contracts.md` §8.2 |
| `compute_failure_stats`, `top_failing_ips` (égalité : ordre numérique) | CDC F3 |
| `detect_r1`, `detect_r2` : fenêtre **inclusive**, seuils de `RuleConfig`, règle désactivée → liste vide | INT-01, `contracts.md` §8.3 |
| `alert_id` : R1 ancrée sur le 1er échec de la rafale ; R2 ancrée sur le **succès**, clé (IP, compte) | `contracts.md` §8.5, INT-15 |
| Zone C de `main.py` : `run_analyze` → résumé (lignes lues, événements, non reconnues, ignorées, doublons), top 3, alertes « détectées » vs « nouvelles » | INT-16, INT-20 |

L'enregistrement des alertes (`merge_alerts`, `save_alerts`) appartient au Lot D : en attendant sa fusion,
`run_analyze` affiche les alertes détectées ; le branchement sur la persistance se fait lors de l'intégration.

## Données

`data/ssh.log` — résultats attendus détaillés : `formats-donnees.md` §6 (R1 / R2 positifs et contre-exemples,
fenêtre exacte, seuil − 1, 5 lignes non reconnues, 1 ligne ignorée, IPv6, jour sur un chiffre, ligne dupliquée légitime).

## Tests à écrire (`tests/test_logs.py`)

T12 à T22h : formats ; malformées ; fichier vide ; désordre ; R1 (T16, T16a seuil exact, T17 seuil − 1,
T18a fenêtre exacte, T18b dépassement d'une seconde) ; R2 (T19, T20) ; seuils modifiés (T21) ;
déduplication et rapprochement (T22 à T22h, dont « même IP, comptes différents » et « même compte, IP différentes »).
**Expérience S3 :** remplacer `>=` par `>` et vérifier que T16a échoue.

## Crash Test

Cas 1 (logs vides), 3 (ligne incorrecte), 6 (seuil exact et seuil − 1), 7 (analyse répétée, partie détection).
