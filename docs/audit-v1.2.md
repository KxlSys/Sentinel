# Audit pré-lancement v1.2.0 (01/12/2026)

Contrôles proportionnés à un TP de Licence professionnelle, réalisés par Claude (IA) avant publication.
Aucune vérification humaine n'est consignée ici.

## 1. Contrôles de livraison (automatisés, 32/32)

Script : [`audit/controles_livraison_v12.py`](audit/controles_livraison_v12.py) — sortie :
[`audit/controles_livraison_v12.log`](audit/controles_livraison_v12.log). Il travaille sur une copie
temporaire du projet.

| Domaine | Vérifié | Résultat |
|---|---|---|
| Migration v1.1 répétée | 3 redémarrages, 6 requêtes : une seule reprise ; 4 alertes et INC-0001 conservés, sans doublon ; fichiers v1.1 d'origine intacts ; nouvelle analyse : 0 nouvelle alerte ; lien alerte → INC-0001 conservé | OK |
| Isolation des jeux | alertes démonstration / inédites disjointes ; aucun incident partagé | OK |
| Obsolescence | journal source modifié → analyse « obsolète », enregistrement refusé ; fichier importé remplacé → nouveau dossier de résultats, anciens conservés et retrouvés au retour au fichier d'origine | OK |
| Imports | > 1 Mio, 3 Mio (413 → message), extension interdite, binaire, sans CSRF (400) refusés, rien n'est conservé ; autres routes limitées à 16 Kio (413) | OK |
| Persistance | tableau de bord identique après redémarrage | OK |
| Liens et boutons | 30 pages parcourues : aucun lien en erreur ; chaque formulaire POST a son jeton CSRF et une action existante ; boutons typés ; téléchargement des 3 rapports | OK |
| Formulaires et accessibilité | chaque champ a un libellé (`for` ou `<label>` englobant) ; valeurs invalides refusées (jeu inconnu, transition interdite) | OK |
| Erreurs HTTP | 404 et 405 : page Sentinel en français | OK |
| Performance | page la plus lente 114 ms, médiane 37 ms ; actualisation complète 84 ms (client de test, poste de développement) | OK |
| Sauvegarde / restauration | sans `out/web/` : démarrage propre ; copie de `out/web/` restaurée : historique identique | OK |

## 2. Autres contrôles

| Contrôle | Résultat |
|---|---|
| Tests | 214 réussis ; sans Flask : 174 réussis, 40 ignorés |
| Ligne de commande | `--version`, `inventory`, `supervision`, `analyze`, `incidents`, `report` : code 0 ; `src/` identique à la v1.1.0 hors numéro de version |
| Secrets | aucun dans le diff (recherche de clés, jetons, mots de passe ; seuls les jetons fictifs des tests) |
| Dépendances | base OSV interrogée le 01/12/2026 : aucune vulnérabilité connue sur les 8 paquets (Flask 3.1.3, Werkzeug 3.1.9, Jinja2 3.1.6, MarkupSafe 3.0.4, itsdangerous 2.2.0, click 8.5.1, blinker 1.9.0, waitress 3.0.2) |
| CSRF, en-têtes | jeton sur tous les POST ; CSP sans `unsafe-inline`, `X-Frame-Options: DENY`, `nosniff` (tests `PagesTest`) |
| Responsive | captures réelles à 390 px sans débordement horizontal (`captures/web-v12/19` à `21`) |
| Contrastes | couples texte / fond nouveaux ≥ 6,6:1 (WCAG AA : 4,5:1) |
| Navigateur | démonstration en 15 étapes dans Chrome : aucune erreur JavaScript, CSP ni console |
| Documentation | README, CHANGELOG, guide utilisateur, procédure de déploiement, migration et retour arrière relus |

## 3. Contrôles non applicables au TP

| Contrôle | Raison |
|---|---|
| Authentification, gestion des comptes | outil local, accès limité à `127.0.0.1` et au tunnel SSH (documenté comme limite) |
| HTTPS / certificats | aucune exposition réseau ; le tunnel SSH chiffre l'accès distant |
| Test de charge, montée en charge | usage par une équipe de 4 sur des données fictives ; un seul processus par conception |
| Test d'intrusion, analyse statique outillée | hors du cadre d'un TP ; remplacés par les tests ciblés (CSRF, traversée, échappement, limites) |
| Audit d'accessibilité complet (lecteur d'écran) | non réalisé ; contrôles limités aux libellés, au focus visible et aux contrastes |
| Sauvegarde automatisée, supervision du service | aucun service système créé ; sauvegarde manuelle de `out/web/` documentée |
| Recette sur le serveur de l'équipe | réservée à Muse IA (`deploiement-web.md` § 6) |
