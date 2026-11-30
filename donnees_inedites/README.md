# Jeu de données inédit (T31)

Second jeu de données fictives, **différent de celui du développement** (`data/`), pour démontrer que le
logiciel fonctionne sur des données inconnues, avec **d'autres seuils**, sans modifier le code
(cahier des charges §11, support S3 §6).

Origine : le journal `auth.log` et les cas de l'inventaire et des scénarios viennent de l'implémentation
indépendante réalisée par un membre de l'équipe (archive `assr-sentinel.zip`, 30/11/2026). Ils ont été
convertis aux formats de Sentinel ; `auth.log` est repris **sans modification**. Un cas de résultats
contradictoires et un fichier vide ont été ajoutés.

```bash
python main.py --config donnees_inedites/config.json            # menu
python main.py --config donnees_inedites/config.json analyze    # ou une commande
```

Les sauvegardes et rapports vont dans `out/inedit/` (non versionné).

## Différences avec `data/`

| Élément | `data/` (développement) | `donnees_inedites/` |
|---|---|---|
| Inventaire | JSON, machines `srv-*` | **CSV**, machines `M01` à `M08` |
| Seuil R2 | 5 échecs | **3 échecs** |
| Fuseau des journaux | UTC | **+01:00** |
| Journaux | 1 fichier | **2 fichiers**, dont un **vide** |
| Anomalies affichées | 20 | 10 |

## Résultats attendus et obtenus (30/11/2026)

| Contrôle | Attendu | Obtenu |
|---|---|---|
| Inventaire | 4 machines valides ; rejets : doublon `M02`, IP `192.168.300.1`, port 70000, nom manquant, environnement `preprod` | 4 valides, 6 anomalies (le port 70000 donne `INVALID_SERVICE` puis `NO_VALID_SERVICE`) |
| Supervision | M01:443 DOWN, M02:3306 ERROR, M02:22 UP (résultat le plus récent), M03:22 conflit → DOWN, M04:53 sans scénario → ERROR | 3 UP, 2 DOWN, 2 ERROR — disponibilité 43 % ; statut `PEUT-ETRE` et entrée incomplète signalés |
| R1 (5 en 10 min) | `203.0.113.10` (5 échecs en 4 min 45, lignes désordonnées) : alerte ; `198.51.100.7` (étalés sur 31 min) : non | 1 alerte R1 sur `203.0.113.10` |
| R2 (3 en 10 min) | `admin` / `192.0.2.50` (3 échecs puis succès) : alerte ; `alice` (2 échecs) et `bob` (succès 28 min après) : non | 1 alerte R2 sur `admin` |
| Lignes malformées | CRON, texte libre, date impossible, ligne sans date | 4 lignes non reconnues, listées |
| Fichier vide | traité sans erreur | 2 fichiers analysés, 25 lignes |
| Analyse répétée | aucun doublon | « nouvelles alertes enregistrées : 0 » |
| Incident, redémarrage, identifiant inconnu, rapport | conformes | conformes (`INC-0009` → erreur, code 1 ; 14 anomalies au rapport = 6 + 4 + 4) |

Test automatisé : `tests/test_cli.py::UnseenDataTest`.
