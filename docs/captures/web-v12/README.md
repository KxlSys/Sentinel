# Captures réelles — interface web v1.2

Captures **réelles** (aucune maquette) prises le 01/12/2026 pendant la démonstration en 15 étapes, dans
Chrome sans interface piloté par le protocole DevTools (`demo_v12.mjs`) : chaque étape clique sur les
boutons de l'interface servie par waitress, comme un utilisateur. Ordinateur : 1440 px ; smartphone :
390 px (émulation d'appareil). Journaux complets : `demo-navigateur-etapes-1-14.log` et
`demo-navigateur-etape-15.log` (après arrêt et relance réels du serveur) ; indicateurs avant / après le
changement de jeu : `indicateurs-avant-apres.json`.

| Capture | Contenu |
|---|---|
| `01-tableau-de-bord-initial` | jeu de démonstration, aucune exécution (états vides) |
| `02-supervision`, `02b-supervision-filtre-down` | supervision à la demande, filtre DOWN |
| `03-analyse-ssh`, `03b-analyse-filtre-ip` | analyse SSH, filtre échecs + IP |
| `04-alertes` | alertes enregistrées (sans doublon après deux clics) |
| `05-incident-cree`, `06-incident-statut`, `06b-incidents` | incident créé, passé à IN_PROGRESS |
| `07-avant-changement-de-jeu` | tableau de bord du jeu de démonstration |
| `08-jeu-inedit-avant-traitement`, `09-apres-changement-de-jeu` | données inédites : avant et après traitement |
| `10-formulaire-import`, `11-resultat-validation`, `12-fichier-rejete` | import, validation, rejet d'un JSON invalide |
| `13-sources-de-donnees` | 3 fichiers actifs, jeu importé complet |
| `14-tableau-de-bord-import` | jeu importé traité |
| `15-rapports`, `16-historique` | rapports générés, historique des opérations et graphiques |
| `17-inventaire`, `18-parametres` | pages inchangées dans leur principe |
| `19-mobile-tableau-de-bord`, `20-mobile-sources`, `21-mobile-menu` | smartphone 390 px |
| `22-apres-redemarrage` | après redémarrage du serveur : jeu actif et résultats conservés |
