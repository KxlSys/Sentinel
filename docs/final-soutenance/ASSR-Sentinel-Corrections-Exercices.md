# Exercices pratiques - corrections

Ces corrections expliquent le raisonnement attendu. Elles ne remplacent pas une lecture du code ni l'exécution des tests associés.

## A - corrections

### A1

La clé est le tuple `(machine_id, name, ip, environment)`. Après trois lignes, le dictionnaire contient une seule entrée pour `M01` dont `services` contient trois dictionnaires. `_validate` transforme ensuite cette entrée en un `Machine` contenant un tuple de trois `Service`. Le regroupement est fait avant les règles de validation pour que CSV et JSON aient la même structure métier.

### A2

1. Le premier `M02` est rejeté avec `INVALID_IP`; son identifiant n'est pas ajouté à `seen_ids`.
2. Le deuxième `M02` est donc conservé : c'est la première occurrence **valide**.
3. `M03` reçoit `INVALID_SERVICE`, puis `NO_VALID_SERVICE` car son unique port est hors de `1..65535`; la machine est rejetée.

L'ordre évite qu'une donnée invalide bloque une donnée ultérieure correcte.

### A3

`FEATURES` relie la touche `1` au nom de commande `inventory`. `HANDLERS` relie ensuite `inventory` à `commandes.run_inventory`. Le menu appelle `run_feature` avec l'objet `Feature`; le mode arguments retrouve le même objet et appelle aussi `run_feature`. La logique de lecture n'est pas dupliquée.

## B - corrections

### B1

La date la plus récente est 10:05. À cette date, `ERROR` est retenu car `STATUS_SEVERITY` donne une gravité plus élevée à `ERROR` qu'à `DOWN`. Une anomalie `CONFLICTING_RESULTS` est ajoutée. Le résultat de 10:00 ne compte plus parce qu'il est plus ancien.

### B2

Il y a 7 services au total et 3 sont `UP`, donc la disponibilité est `3 / 7`, soit environ 43 %. Avec zéro service, le résultat est `None`, pas `0 %`, car aucune disponibilité ne peut être calculée et une division par zéro serait une erreur.

### B3

Le troisième service produit un `SupervisionResult` de statut `ERROR`, sans horodatage, avec le détail « aucun résultat dans le scénario ». Une anomalie `MISSING_SCENARIO` est ajoutée. Le garder dans le rapport montre honnêtement qu'un service attendu n'a pas été supervisé.

## C - corrections

### C1

- Première ligne : événement `FAILURE` pour `admin` et `203.0.113.10`.
- Deuxième ligne : événement `SUCCESS` pour le même compte et la même IP.
- Troisième ligne : ligne ignorée : `INVALID_USER` annonce une tentative déjà comptée par la ligne `Failed` associée et ne doit pas créer un second échec.
- Quatrième ligne : anomalie `UNRECOGNIZED_LINE`.

### C2

La première série déclenche R1 : 10:10 est exactement à 10 minutes de 10:00. La seconde ne déclenche pas avec ces trois événements, car 10:10:01 dépasse la fenêtre d'une seconde. La condition est `failures[end + 1].timestamp - failures[start].timestamp <= window`.

### C3

La réussite de `bob` ne déclenche pas R2 : les échecs sont associés à `alice`, et la clé est `(user, ip)`. La réussite de `alice` à 10:04 déclenche une alerte R2 : ses deux échecs sont dans les cinq minutes précédentes pour la même IP et le même compte.

### C4

Un doublon d'événement est une ligne déjà rencontrée lors de la lecture : `parse_files` compare `event.event_id` à `seen`. Une alerte déjà connue concerne la persistance entre analyses : `merge_alerts` appelle `_same_alert` sur les alertes déjà enregistrées. Les deux contrôles n'agissent pas au même moment ni sur le même objet métier.

## D - corrections

### D1

La table exacte est dans `src/models.py`; à l'oral, la montrer plutôt que l'inventer. `change_status` lit les destinations autorisées pour le statut courant. Une destination absente provoque `InvalidTransitionError` avant que l'incident ou son historique soit modifié.

### D2

En succès : créer le dossier au besoin, écrire le JSON dans un temporaire du même dossier, vider et synchroniser le flux, puis appeler `os.replace(temp_name, path)`. En échec avant `os.replace`, l'ancien fichier cible est conservé et le temporaire est supprimé. Cette stratégie est vérifiée par `test_failed_write_keeps_old_file_and_leaves_no_temp_file`.

### D3

La deuxième conversion lève `DuplicateIncidentError`, car un incident porte déjà le même `alert_id`. Elle ne crée ni `INC-0004` ni une seconde entrée dans l'historique.

### D4

- Tableur et une ligne par service : CSV.
- Synthèse lisible rapidement par une personne : TXT.
- Réutilisation structurée par une application : JSON.

## Correction de la mise en pratique CLI

| Commande | Entrées principales | Fonction d'interface | Sortie principale |
|---|---|---|---|
| `inventory` | configuration + inventaire | `run_inventory` | tableau machines/services + anomalies |
| `supervision` | inventaire + scénario | `run_supervision` | résultats, bilans par machine et global |
| `analyze` | journal SSH + règles | `run_analyze` | événements, statistiques, alertes sauvegardées |
| `report` | résultats disponibles + alertes/incidents | `run_report` | CSV, JSON et TXT dans le répertoire de rapports |
