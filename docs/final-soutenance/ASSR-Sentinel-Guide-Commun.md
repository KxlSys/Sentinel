# Guide commun - comprendre ASSR Sentinel v1.2.1

Ce guide est à lire par les quatre étudiants. Chaque étudiant devient responsable d'un périmètre, mais doit aussi pouvoir expliquer le chemin global d'une donnée et les limites du projet.

## 1. Objectif

ASSR Sentinel est une application Python de démonstration pour la supervision de services, l'analyse de journaux SSH et le suivi d'incidents. Elle travaille sur des données fictives locales : inventaire de machines, scénario de supervision et journaux SSH.

Les fonctionnalités obligatoires sont :

1. charger et valider un inventaire JSON ou CSV ;
2. simuler des statuts de services `UP`, `DOWN` et `ERROR` ;
3. parser des journaux SSH et détecter les règles R1 et R2 ;
4. transformer des alertes en incidents, avec historique et statuts ;
5. exporter des rapports CSV, JSON et TXT ;
6. proposer un menu CLI et des commandes Python non interactives.

L'interface web Flask est une extension facultative. Elle rend les mêmes informations plus confortables à consulter, mais elle ne remplace pas la CLI lors de la démonstration obligatoire.

## 2. Architecture générale

```text
config.json
    |
    v
src/config.py  ---> AppConfig validée (chemins, seuils, fuseau horaire)
    |
    +-- src/inventory.py     <-- data/inventory.json ou .csv
    +-- src/supervision.py   <-- data/scenarios.json
    +-- src/logs.py          <-- data/ssh.log
    +-- src/incidents.py     <-> out/alerts.json, out/incidents.json
    +-- src/rapports.py      ---> out/supervision.csv, alertes-incidents.json, resume.txt
    |
    v
src/commandes.py (orchestration et affichage)
    |
    +-- main.py : CLI obligatoire
    +-- web/ : interface Flask facultative
```

`src/models.py` contient les objets échangés entre modules : `Machine`, `Service`, `SupervisionResult`, `Alert`, `Incident` et leurs énumérations. `src/exceptions.py` centralise les erreurs prévues. Ce découpage évite que la CLI, la logique métier et l'affichage soient mélangés.

## 3. Parcours des données

### Inventaire et supervision

1. `main.py` lit les arguments, puis appelle `config.load_config`.
2. `commandes.run_inventory` ou `commandes.run_supervision` appelle `inventory.load_inventory`.
3. L'inventaire valide devient une liste de `Machine` contenant des `Service`.
4. La supervision lit le scénario, associe un résultat à chaque service et construit un `SupervisionReport`.
5. La CLI affiche les résultats ; `rapports.py` peut ensuite les exporter.

### Journaux, alertes et incidents

1. `logs.parse_files` lit les lignes SSH, conserve les événements exploitables et signale les lignes anormales sans arrêter l'analyse.
2. `detect_r1` et `detect_r2` produisent des `Alert` à partir des seuils de `config.json`.
3. `incidents.merge_alerts` déduplique les alertes, puis les sauvegarde dans un JSON.
4. Une alerte sélectionnée crée un `Incident` ; `change_status` ajoute toute transition à son historique.
5. `rapports.py` produit les formats demandés.

## 4. Rôle de la CLI

La CLI est le point d'entrée `main.py`. Sans commande, elle affiche un menu interactif. Avec une commande, elle est utilisable dans un script et retourne un code de sortie : `0` si tout se passe bien, `1` pour une erreur métier attendue, `2` pour un argument invalide et `130` après `Ctrl+C`.

```powershell
python main.py inventory
python main.py supervision
python main.py analyze
python main.py incidents
python main.py report
```

Les deux modes appellent le même catalogue `FEATURES` et le même dictionnaire `HANDLERS`. Cela évite d'avoir une logique différente dans le menu et dans les commandes.

## 5. Interface web et Flask

Le package `web/` est facultatif. Flask reçoit une requête HTTP, appelle des services applicatifs puis rend un gabarit HTML. Les routes sont définies dans `web/routes.py`, les gabarits dans `web/templates/` et les styles dans `web/static/`.

La présence de Flask ne doit pas être nécessaire pour utiliser la CLI hors ligne : la création de l'application web est différée et les tests CLI restent exécutables sans Flask. Pour la soutenance, ne lancer la web que si l'environnement a été vérifié ; ne pas en faire un point de dépendance de la démo.

## 6. Git, GitHub et White Devils

- **Git** enregistre les versions, branches et commits localement.
- **GitHub** héberge le dépôt, les revues et l'intégration continue.
- **White Devils** est l'environnement de déploiement déjà géré par l'équipe. Aucune action serveur n'est nécessaire pour cette soutenance et aucune démonstration ne doit dépendre d'Internet.

Pour expliquer une correction, montrer idéalement : l'anomalie, le test de non-régression, puis le commit. Ne jamais réécrire l'historique ni attribuer artificiellement une contribution.

## 7. Tests automatisés

La version étudiée compte 223 tests réussis. Les tests sont rangés par thème dans `tests/` :

| Thème | Fichier de tests principal |
|---|---|
| Inventaire | `tests/test_inventory.py` |
| Configuration et CLI | `tests/test_config.py`, `tests/test_cli.py` |
| Supervision | `tests/test_supervision.py` |
| Journaux et détection | `tests/test_logs.py` |
| Incidents | `tests/test_incidents.py` |
| Rapports | `tests/test_rapports.py` |
| Interface web facultative | `tests/test_web.py` |

Un test ne prouve pas que tout est parfait : il prouve qu'un comportement attendu est contrôlé pour des données précises. L'oral doit montrer ce lien entre une règle, le code et un test, plutôt que réciter un nombre de tests.

## 8. Limites et extensions

| Élément | État dans v1.2.1 |
|---|---|
| Inventaire CSV/JSON, validation, anomalies | obligatoire, réalisé |
| Supervision par scénario local | obligatoire, réalisée |
| Contrôle TCP réel avec `socket.create_connection` | facultatif, non implémenté |
| Parsing SSH, règles R1/R2, statistiques | obligatoire, réalisé |
| Incidents, persistance et rapports | obligatoire, réalisé |
| CLI et menu interactif | obligatoire, réalisés |
| Interface web Flask | extension facultative, réalisée |
| Données ou cibles de production | hors périmètre : données fictives seulement |

Une réponse honnête à une question de limite est préférable à une promesse : Sentinel ne contacte pas de services réels et ne remplace pas un outil de production.

## 9. Révision commune minimale

- [ ] Je peux dessiner le parcours `config -> modules métier -> commandes -> CLI/web -> rapports`.
- [ ] Je sais dire pourquoi les modules `src/` sont séparés.
- [ ] Je sais lancer la suite de tests et une commande CLI hors ligne.
- [ ] Je sais distinguer le socle obligatoire de l'extension web et du TCP réel non implémenté.
- [ ] Je connais le rôle de Git, GitHub et White Devils sans révéler d'information privée.
- [ ] J'ai lu les trois autres dossiers individuels, au moins leurs périmètres, données, fonctions et tests.
