# Exercices pratiques - énoncés uniquement

Ne pas consulter les corrections avant d'avoir écrit une réponse ou exécuté le test correspondant. Les exercices sont conçus pour comprendre la logique, pas pour mémoriser une formule.

## A - inventaire, configuration et CLI

### A1 - Regroupement CSV

Une machine `M01` apparaît sur trois lignes CSV avec les mêmes valeurs `machine_id`, nom, IP et environnement, mais trois services différents. Décrivez la clé du dictionnaire de regroupement, son contenu après lecture et l'objet final obtenu après validation.

### A2 - Ordre de validation

Considérez trois enregistrements :

1. `M02` avec une IP invalide ;
2. `M02` avec une IP valide et un service SSH valide ;
3. `M03` avec un seul service au port `70000`.

Pour chacun, indiquez machine conservée ou rejetée, anomalies et raison de l'ordre des contrôles.

### A3 - Lecture de CLI

Expliquez comment le choix `1` du menu et la commande `python main.py inventory` atteignent tous deux la fonction `commandes.run_inventory`. Nommez les deux structures de `main.py` impliquées.

## B - supervision

### B1 - Départage

Un service `M01:22` reçoit ces résultats : `UP` à 10:00, `DOWN` à 10:05 et `ERROR` à 10:05. Quel résultat est retenu ? Quelle anomalie est ajoutée ? Justifiez dans l'ordre exact des règles.

### B2 - Disponibilité

Un rapport contient 3 services `UP`, 2 `DOWN` et 2 `ERROR`. Calculez la disponibilité. Quelle valeur doit-on retourner avec zéro service, et pourquoi ?

### B3 - Scénario incomplet

L'inventaire contient trois services. Le scénario n'en cite que deux, qui sont valides. Décrivez la troisième ligne de résultat et l'anomalie attendue. Expliquez pourquoi ne pas la supprimer.

## C - journaux et détection

### C1 - Classification de lignes

Pour chacune des lignes suivantes, indiquez : événement succès, événement échec, ligne ignorée ou anomalie non reconnue.

```text
Nov 30 10:00:00 host sshd[120]: Failed password for admin from 203.0.113.10 port 22 ssh2
Nov 30 10:01:00 host sshd[121]: Accepted password for admin from 203.0.113.10 port 22 ssh2
Nov 30 10:02:00 host sshd[122]: Invalid user root from 203.0.113.10 port 22
message sans format
```

### C2 - Fenêtre R1

Le seuil est 3 et la fenêtre est 10 minutes. Une IP a des échecs à 10:00, 10:05 et 10:10. Une autre série est à 10:00, 10:05 et 10:10:01. Laquelle déclenche R1 ? Citez la comparaison du code qui tranche.

### C3 - R2 et clé métier

Le seuil est 2 et la fenêtre est 5 minutes. À 10:00 et 10:02, `alice` échoue depuis `198.51.100.5`. À 10:03, `bob` réussit depuis cette IP. À 10:04, `alice` réussit depuis cette IP. Quelles alertes R2 sont créées ? Pourquoi ?

### C4 - Doublons

Expliquez la différence entre un doublon d'événement lu dans les journaux et une alerte déjà connue dans `out/alerts.json`. Donnez une fonction responsable de chaque contrôle.

## D - incidents et rapports

### D1 - Machine à états

Dessinez les transitions autorisées entre `OPEN`, `IN_PROGRESS` et `RESOLVED` à partir de `ALLOWED_TRANSITIONS`. Quelle erreur doit apparaître si l'on demande une transition interdite ?

### D2 - Écriture atomique

Racontez les étapes de `write_json_atomic` lors d'un succès, puis lors d'un échec d'écriture avant `os.replace`. Quel fichier garde-t-on dans chaque cas ?

### D3 - Incident déjà créé

Une alerte `R1-abc` est déjà liée à `INC-0003`. Que doit faire une seconde conversion de la même alerte ? Quelle exception le signale ?

### D4 - Choisir un format de rapport

Associez chaque besoin à CSV, JSON ou TXT : importer une ligne par service dans un tableur ; transmettre une synthèse lisible ; réutiliser alertes et incidents dans une autre application.

## Exercices de mise en pratique CLI

Exécuter depuis la racine du dépôt, sans Internet :

```powershell
python main.py --no-color inventory
python main.py --no-color supervision
python main.py --no-color analyze
python main.py --no-color report
```

Pour chaque commande, noter : fichier d'entrée, fonction `run_*` appelée, objet métier produit, sortie attendue. Les commandes peuvent créer ou actualiser les fichiers de démonstration dans `out/`; ne pas les committer.
