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
| `display.max_anomalies` | entier, **facultatif** | 0 à 10 000 ; absent = 20 (INT-20) ; présentation console uniquement | `20` |

- Encodage : UTF-8, **avec ou sans BOM** (un fichier enregistré par le Bloc-notes ou PowerShell 5 est accepté).
  Tous les fichiers de données (inventaire, scénarios, journaux) doivent être lus de la même façon (`encoding="utf-8-sig"`).
- Chemins relatifs : résolus depuis **le dossier contenant le fichier de configuration**. Un chemin contenant un caractère de contrôle est refusé.
- Fuseau : `"UTC"` (ou `"Z"`) ou un décalage de `-12:00`… `+14:00` (au plus ±14:00).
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
Lignes avec le même `machine_id` mais un autre nom / IP / environnement : autre machine, traitée comme un doublon d'identifiant (la première occurrence valide est gardée), comme en JSON.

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

Spécification arrêtée en P0-GATE (décision INT-21). Fichiers texte UTF-8 (avec ou sans BOM), une entrée par
ligne, fins de ligne LF ou CRLF. **Le moteur d'analyse n'est pas encore implémenté** (Lot C).

### 5.1 Structure d'une ligne

```text
<horodatage> <hôte> sshd[<pid>]: <message>
```

Seules les lignes dont le programme est `sshd` (avec ou sans `[pid]`) peuvent produire un événement.

### 5.2 Horodatages acceptés

| Format | Exemple | Année | Fuseau |
|---|---|---|---|
| Syslog classique (RFC 3164) | `Nov 30 08:00:05` | `logs.default_year` (année courante si absent) | `logs.default_timezone` |
| Syslog, jour sur un chiffre (complété par une **espace**) | `Dec  1 00:00:05` | idem | idem |
| ISO 8601 / RFC 5424 | `2026-11-30T09:00:00+00:00`, `2026-11-30T09:00:00Z` | dans la ligne | dans la ligne |
| ISO 8601 avec fractions de seconde (rsyslog haute précision) | `2026-11-30T09:00:00.123456+01:00` | dans la ligne | dans la ligne |
| ISO 8601 sans fuseau | `2026-11-30T09:00:00` | dans la ligne | `logs.default_timezone` |

Mois syslog en anglais (`Jan` à `Dec`), insensibles à la casse. Une date impossible (`Nov 31`, `99:99:99`) rend la ligne non reconnue.

### 5.3 Messages reconnus

`<méthode>` ∈ `password`, `publickey`, `keyboard-interactive/pam`, `hostbased`, `gssapi-with-mic`, `none`.
`<ip>` : adresse **IPv4 ou IPv6** valide ; ` port <n>` et la fin de ligne (`ssh2`, empreinte de clé…) sont facultatifs.

| # | Message `sshd` | Résultat | Compte | Cas |
|---|---|---|---|---|
| M1 | `Accepted <méthode> for <compte> from <ip> …` | **SUCCESS** | `<compte>` | connexion acceptée |
| M2 | `Failed <méthode> for <compte> from <ip> …` | **FAILURE** | `<compte>` | authentification refusée |
| M3 | `Failed <méthode> for invalid user <compte> from <ip> …` | **FAILURE** | `<compte>` | compte invalide |
| M4 | `User <compte> from <ip> not allowed because …` | **FAILURE** | `<compte>` | connexion refusée par la politique (`AllowUsers`, `DenyUsers`…) |
| M5 | `Invalid user <compte> from <ip> …` | **ignorée et comptée** (`ignored_lines`) | — | compte invalide : annonce la tentative, **pas** une tentative distincte |

Pourquoi M5 n'est pas un échec : OpenSSH écrit `Invalid user guest from …` **puis**
`Failed password for invalid user guest from …` pour la même tentative. Compter les deux doublerait
les échecs et fausserait R1. La ligne M5 est donc reconnue, comptée à part, jamais perdue.

### 5.4 Lignes non reconnues (anomalie `UNRECOGNIZED_LINE`)

Toute autre ligne : autre programme (`CRON`, `systemd`…), autres messages `sshd` (`Connection closed`,
`Disconnected from`, `Received disconnect`, `pam_unix(sshd:session)`, `maximum authentication attempts exceeded`…),
message tronqué, date impossible, adresse qui n'est pas une IP valide (nom d'hôte quand `UseDNS yes`), texte libre.
Elles sont **comptées et listées** (fichier + numéro de ligne), jamais supprimées en silence.
Les lignes vides sont ignorées sans anomalie.

### 5.5 Limites connues

| Limite | Conséquence |
|---|---|
| `message repeated N times: [ … ]` (compression rsyslog) | non reconnue → anomalie visible ; les N répétitions ne sont **pas** comptées |
| Journaux `journalctl` au format JSON, journaux Windows/OpenSSH pour Windows | non pris en charge |
| `Invalid user …` sans ligne `Failed … invalid user …` correspondante (déconnexion avant mot de passe) | la tentative n'est pas comptée comme échec |
| Syslog sans année, journal à cheval sur le 31 décembre | toutes les lignes reçoivent `default_year` |
| Comptes contenant des espaces | non pris en charge (le compte est le mot qui suit `for` / `user`) |
| IPv6 | acceptée dans les journaux ; l'inventaire, lui, reste IPv4 (CDC F1) |

## 6. Contenu du jeu de démonstration (`data/ssh.log`)

| Situation | IP / compte | Attendu (config par défaut N=5, M=10) |
|---|---|---|
| 6 échecs en 4 min 25 s, lignes désordonnées, une ligne dupliquée légitime | `203.0.113.45` | R1 déclenchée |
| 5 échecs étalés sur 11 min | `203.0.113.77` | R1 **non** déclenchée |
| 5 échecs sur exactement 10 min | `198.51.100.99` | R1 déclenchée : fenêtre inclusive, INT-01 (T18a) |
| dans la série `203.0.113.77`, toute fenêtre de 10 min contient 4 échecs | `203.0.113.77` | seuil − 1 : pas d'alerte (T17) |
| 5 échecs puis succès 4 min 10 s après le 1er | `198.51.100.23` / `deploy` | R2 déclenchée (et R1) |
| 5 échecs sur 12 min puis succès ; 3 échecs seulement dans les 10 min | `198.51.100.42` / `alice` | R2 **non** déclenchée |
| Ligne CRON, texte libre, ligne tronquée, date impossible, `message repeated` | — | **5** lignes non reconnues |
| Ligne vide | — | ignorée |
| `Invalid user guest` puis `Failed password for invalid user guest` | `198.51.100.7` | 1 ligne ignorée (M5) + 1 échec (M3) |
| `User backup … not allowed` | `198.51.100.7` / `backup` | 1 échec (M4) ; 2 échecs au total : pas de R1 |
| `Failed publickey` depuis une adresse IPv6 | `2001:db8::25` / `bob` | 1 échec (M2) |
| `Accepted keyboard-interactive/pam`, jour `Dec  1` sur un chiffre | `192.0.2.40` / `alice` | 1 succès (M1), 2026-12-01 00:00:05 UTC |

Top 3 attendu des IP en échec : `203.0.113.45` (6), puis, à égalité à 5 échecs, les deux plus petites
adresses dans l'ordre **numérique** : `198.51.100.23`, `198.51.100.42`.

## 7. Fichiers produits (dans `reports.output_directory`)

Formats précis à définir en Phase 3 : `supervision.csv`, `alertes-incidents.json`, `resume.txt`,
ainsi que les fichiers de persistance `alerts.json` et `incidents.json`.
