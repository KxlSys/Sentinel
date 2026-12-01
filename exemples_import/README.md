# Exemples de fichiers à importer (v1.2)

Troisième jeu de données **entièrement fictif** (« site annexe »), prévu pour la démonstration de la
page **Sources de données** de l'interface web. Il n'est utilisé par aucun test de la ligne de commande
et le dossier `data/` n'est pas modifié.

| Fichier | Type à choisir | Contenu |
|---|---|---|
| `inventaire-annexe.csv` | Inventaire | 3 machines valides (5 services) + 1 machine à l'IP invalide (anomalie partielle) |
| `scenario-annexe.json` | Scénario de supervision | 5 résultats : 3 UP, 1 DOWN, 1 ERROR |
| `auth-annexe.log` | Journal SSH | force brute sur `203.0.113.77` (R1) ; 5 échecs puis un succès pour `compta` depuis `198.51.100.23` (R1 et R2) ; 2 lignes non reconnues (« Connection closed » et une ligne illisible) |
| `invalide-scenario.json` | Scénario de supervision | JSON mal formé : **doit être rejeté** sans modifier les données actives |

Adresses IP : plages privées et plages réservées à la documentation (RFC 5737) uniquement.
