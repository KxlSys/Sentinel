# Guide d'utilisation de l'interface web (v1.2)

L'interface web reprend les traitements de la ligne de commande (même moteur `src/`) et permet une
démonstration complète **depuis le navigateur seul**. Toutes les données sont fictives.

## 1. L'écran

- **Bandeau du haut** : le **jeu de données actif**, toujours visible, et le sélecteur pour en changer.
- **Menu latéral** (bouton ☰ sur smartphone) : Tableau de bord, Sources de données, Inventaire, Supervision,
  Analyse SSH, Alertes, Incidents, Rapports, Historique, Paramètres R1 / R2.
- **Messages** : chaque action affiche son résultat réel (vert = réussi, rouge = refusé, avec la raison).

## 2. Les trois jeux de données

| Jeu | Fichiers | Usage |
|---|---|---|
| Données de démonstration | `data/` (inventaire JSON, scénario, `ssh.log`) | jeu du développement |
| Données inédites | `donnees_inedites/` (inventaire CSV, seuil R2 = 3, fuseau +01:00) | données jamais vues par le code |
| Données importées | les 3 fichiers **activés** dans « Sources de données » | vos propres fichiers fictifs |

Chaque jeu a **ses propres résultats** (alertes, incidents, exécutions, rapports, seuils R1 / R2) : changer de
jeu ne supprime rien et ne mélange rien ; revenir à un jeu retrouve ses résultats. Le jeu importé n'est
proposé que lorsqu'un fichier de chaque type est activé.

## 3. Importer des fichiers (Sources de données)

1. Choisir le **type** : inventaire (`.csv`, `.json`), scénario de supervision (`.json`) ou journal SSH (`.log`, `.txt`).
2. **Déposer** le fichier dans la zone prévue ou cliquer pour le choisir (1 Mio au maximum, texte UTF-8).
3. « Importer et valider » : le moteur contrôle le fichier comme la ligne de commande.
   - **Valide** : nombre d'éléments valides, anomalies partielles (lignes ignorées) et **aperçu** du contenu.
   - **Rejeté** : erreur bloquante (ex. JSON mal formé) ; le fichier n'est pas conservé et ne peut pas être activé.
4. « Activer ce fichier » (après confirmation) : il devient le fichier de ce type pour le jeu importé.
5. Quand les 3 types sont actifs : « Utiliser les données importées » (ou le sélecteur du bandeau).

Exemples prêts à l'emploi : dossier [`exemples_import/`](../exemples_import/) (dont un fichier volontairement invalide).

## 4. Traiter les données

| Action | Où | Effet |
|---|---|---|
| Lancer la supervision | tableau de bord, Supervision | simulation avec le scénario actif ; résultat **horodaté** ; bilan global et par machine ; filtres statut / machine |
| Lancer l'analyse | Analyse SSH | lecture du journal actif, règles R1 / R2 ; résultat horodaté ; événements filtrables par IP, compte, résultat |
| Enregistrer les alertes | Analyse SSH | ajoute les alertes de la dernière analyse **sans doublon** |
| Analyser les journaux SSH | tableau de bord | analyse + enregistrement en un clic |
| Actualiser les résultats | tableau de bord | supervision + analyse + enregistrement (après confirmation) |
| Générer les rapports | tableau de bord, Rapports | `supervision.csv`, `alertes-incidents.json`, `resume.txt` du jeu actif, téléchargeables |

Les boutons du tableau de bord, de la supervision et de l'analyse actualisent les indicateurs **sans recharger
la page**. Un résultat est marqué **« obsolète »** si un fichier d'entrée ou un seuil a changé depuis : il
suffit de le relancer (l'enregistrement d'alertes issues d'une analyse obsolète est refusé).

## 5. Alertes et incidents

- **Alertes** : recherche (IP, compte, description), filtres règle / gravité / avec ou sans incident ;
  « Créer l'incident » (une alerte → un incident au plus).
- **Incidents** : recherche et filtre par statut ; sur la fiche, changement de statut OPEN → IN_PROGRESS →
  RESOLVED avec commentaire ; seules les transitions autorisées sont proposées.

## 6. Historique et graphiques

La page **Historique** liste les 50 dernières opérations (import, activation, changement de jeu, supervision,
analyse, enregistrement d'alertes, incident, statut, rapports, réglages) avec date, jeu, résultat et
succès / échec. Les graphiques (évolution de la supervision, alertes par analyse, incidents par statut, IP en
échec) sont calculés **uniquement** à partir des résultats enregistrés ; sans exécution, un message
l'indique au lieu d'un graphique vide ou inventé.

## 7. Démonstration complète en 15 étapes (navigateur seul)

1. Jeu « Données de démonstration » (bandeau). 2. Lancer la supervision. 3. Analyse SSH → Lancer l'analyse.
4. Enregistrer les alertes. 5. Alertes → Créer l'incident. 6. Passer l'incident à IN_PROGRESS.
7. Sélectionner « Données inédites ». 8. Actualiser les résultats : les indicateurs changent.
9. Sources de données : importer `exemples_import/` (et constater le rejet du fichier invalide).
10. Activer les 3 fichiers et utiliser les données importées. 11. Actualiser les résultats.
12. Générer les rapports. 13. Télécharger `resume.txt`. 14. Consulter l'historique.
15. Redémarrer le serveur : le jeu actif et tous les résultats sont conservés.

Déroulé réel enregistré (Chrome, captures et journaux) : [`docs/captures/web-v12/`](captures/web-v12/).
