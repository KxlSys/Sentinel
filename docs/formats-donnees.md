# Formats de données

Ces formats sont la **spécification publiée** du projet (cahier des charges §11) :
l'enseignant pourra fournir des fichiers inédits qui les respectent.
Toutes les données du dépôt sont **fictives** ; les adresses IP proviennent des plages
réservées à la documentation (RFC 5737 : `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`).

> État : formats définis en Phase 0 et précisés en P0-FINAL. Leur lecture sera implémentée en Phases 1 à 3.
> Le support S3 demande que la démonstration finale utilise **un jeu de données différent** de celui du
> développement : un second jeu sera préparé lors de la qualification (T31).

## 1. `config.json`

| Clé | Type | Contraintes | Exemple |
|---|---|---|---|
| `inventory.path` | chaîne | chemin `.json` ou `.csv` | `"data/inventory.json"` |
| `supervision.mode` | chaîne | `"simulation"` (seule valeur acceptée pour l'instant) | `"simulation"` |
| `supervision.scenario_path` | chaîne | chemin JSON | `"data/scenarios.json"` |
| `supervision.default_timeout_seconds` | nombre | 0,1 à 300 | `3` |
| `logs.paths` | liste de chaînes | non vide | `["data/ssh.log"]` |
| `logs.default_timezone` | chaîne | `"UTC"` ou `"+HH:MM"` / `"-HH:MM"` | `"UTC"` |
| `logs.default_year` | entier, **facultatif** | 1970 à 2100 ; absent = année courante | `2026` |
| `detection.r1` / `detection.r2` `.enabled` | booléen | `true` / `false` | `true` |
| `…failure_threshold` (N) | entier | 1 à 10 000 | `5` |
| `…window_minutes` (M) | entier | 1 à 1 440 | `10` |
| `…severity` | chaîne | `LOW`, `MEDIUM`, `HIGH`, `CRITICAL` | `"HIGH"` |
| `storage.incidents_path` | chaîne | chemin JSON | `"out/incidents.json"` |
| `storage.alerts_path` | chaîne | chemin JSON | `"out/alerts.json"` |
| `reports.output_directory` | chaîne | dossier | `"out"` |

- Chemins relatifs : résolus depuis **le dossier contenant le fichier de configuration**.
- Les valeurs de seuils sont des **paramètres initiaux modifiables**, non imposés par l'enseignant.
- Les clés inconnues sont ignorées ; toute clé obligatoire manquante produit une erreur nommant la clé.

## 2. Inventaire JSON

```json
{
  "machines": [
    {
      "id": "srv-web-01",
      "name": "web01",
      "ip": "192.0.2.10",
      "environment": "production",
      "services": [
        {"name": "http", "port": 80, "timeout": 2}
      ]
    }
  ]
}
```

| Champ | Obligatoire | Règle |
|---|---|---|
| `id` | oui | chaîne non vide, **unique** |
| `name` | oui | chaîne non vide |
| `ip` | oui | IPv4 valide |
| `environment` | oui | `production` ou `test` |
| `services` | oui | liste (éventuellement vide) |
| `services[].name` | oui | chaîne non vide |
| `services[].port` | oui | entier 1 à 65535 |
| `services[].timeout` | non | nombre > 0 (secondes) ; absent → `supervision.default_timeout_seconds` |

## 3. Inventaire CSV

Une ligne **par service** ; les machines sont regroupées par `machine_id`.
Une machine sans service a une ligne avec `service_name`, `port` et `timeout` vides.

```csv
machine_id,name,ip,environment,service_name,port,timeout
srv-web-01,web01,192.0.2.10,production,http,80,2
pc-admin-01,poste-admin,192.0.2.40,test,,,
```

Encodage UTF-8, séparateur virgule, en-tête obligatoire.
Lignes d'une même machine avec des nom / IP / environnement différents : machine rejetée (`INCONSISTENT_ROWS`).

Les règles de validation (rejet d'une machine ou d'un seul service, doublons) sont **identiques en JSON et en CSV** :
voir [`contracts.md`](contracts.md) §2 et les décisions INT-06 à INT-08.

### Résultat attendu sur les inventaires de démonstration

| Fichier | Machines valides | Rejets attendus |
|---|---|---|
| `inventory.json` | `srv-web-01`, `srv-db-01`, `srv-test-01` (3) | `pc-admin-01` (`NO_VALID_SERVICE`, liste vide), 2e `srv-web-01` (`DUPLICATE_ID`), `srv-bad-ip` (`INVALID_IP`), `srv-bad-port` (`INVALID_SERVICE` puis `NO_VALID_SERVICE`), `srv-no-name` (`MISSING_FIELD`) |
| `inventory.csv` | `srv-web-01`, `srv-db-01`, `srv-test-01` (3) | `pc-admin-01` (`NO_VALID_SERVICE`), `srv-bad-ip` (`INVALID_IP`), `srv-bad-port` (port 0 : `INVALID_SERVICE` puis `NO_VALID_SERVICE`) |

`srv-test-01:22` n'a pas de délai : il reçoit `supervision.default_timeout_seconds`.

## 4. Scénarios de supervision (`scenarios.json`)

```json
{
  "results": [
    {"machine_id": "srv-web-01", "port": 443, "timestamp": "2026-11-30T09:00:00+00:00",
     "status": "DOWN", "detail": "connexion refusée (simulée)"}
  ]
}
```

| Champ | Obligatoire | Règle |
|---|---|---|
| `machine_id` | oui | identifiant de l'inventaire |
| `port` | oui | entier 1 à 65535 |
| `timestamp` | oui | ISO 8601 ; sans fuseau → `logs.default_timezone` |
| `status` | oui | `UP`, `DOWN` ou `ERROR` |
| `detail` | non | texte libre |

Résolution des conflits (INT-03 à INT-05) : le résultat valide le plus récent l'emporte ; à horodatage
identique, le statut le plus défavorable (ERROR > DOWN > UP) ; service sans résultat → ERROR.
Dans `data/scenarios.json` : `srv-test-01:8080` a deux résultats (le DOWN de 09:00:02 l'emporte),
`srv-inconnu-99` est hors inventaire, et `MAYBE` est un statut invalide.

## 5. Journaux SSH

Formats reconnus (un événement par ligne) :

| Format | Exemple |
|---|---|
| Syslog | `Nov 30 08:00:05 srv-web-01 sshd[1201]: Failed password for root from 203.0.113.45 port 51122 ssh2` |
| ISO 8601 | `2026-11-30T09:00:00+00:00 srv-web-01 sshd[3001]: Failed password for deploy from 198.51.100.23 port 52000 ssh2` |

Messages reconnus :

| Message `sshd` | Type | Compte |
|---|---|---|
| `Failed password for <compte> from <ip> …` | FAILURE | `<compte>` |
| `Failed password for invalid user <compte> from <ip> …` | FAILURE | `<compte>` |
| `Accepted password for <compte> from <ip> …` | SUCCESS | `<compte>` |
| `Accepted publickey for <compte> from <ip> …` | SUCCESS | `<compte>` |

Toute autre ligne (autre programme, message tronqué, date impossible, texte libre) est **non reconnue** :
elle est comptée et listée comme anomalie, jamais supprimée silencieusement. Les lignes vides sont ignorées sans anomalie.
*À valider en Phase 2 :* d'autres messages (`Invalid user … from …`, `Connection closed by authenticating user …`) pourront être ajoutés s'ils sont jugés utiles.

## 6. Contenu du jeu de démonstration (`data/ssh.log`)

| Situation | IP / compte | Attendu (config par défaut N=5, M=10) |
|---|---|---|
| 6 échecs en 4 min 25 s, lignes désordonnées, une ligne dupliquée légitime | `203.0.113.45` | R1 déclenchée |
| 5 échecs étalés sur 11 min | `203.0.113.77` | R1 **non** déclenchée |
| 5 échecs sur exactement 10 min | `198.51.100.99` | R1 déclenchée : fenêtre inclusive, INT-01 (T18a) |
| dans la série `203.0.113.77`, toute fenêtre de 10 min contient 4 échecs | `203.0.113.77` | seuil − 1 : pas d'alerte (T17) |
| 5 échecs puis succès 4 min 10 s après le 1er | `198.51.100.23` / `deploy` | R2 déclenchée (et R1) |
| 5 échecs sur 12 min puis succès ; 3 échecs seulement dans les 10 min | `198.51.100.42` / `alice` | R2 **non** déclenchée |
| Ligne CRON, texte libre, ligne tronquée, date impossible | — | 4 lignes non reconnues |
| Ligne vide | — | ignorée |

## 7. Fichiers produits (dans `reports.output_directory`)

Formats précis à définir en Phase 3 : `supervision.csv`, `alertes-incidents.json`, `resume.txt`,
ainsi que les fichiers de persistance `alerts.json` et `incidents.json`.
