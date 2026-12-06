# 07 — Comprendre l'interface web (extension facultative)

> CDC §3 : « interface graphique ou web **facultative** et non valorisée au détriment du socle ».
> CDC §15 : « Ajouter une interface web locale simple **sans remplacer** les fonctionnalités obligatoires. »
> **À l'oral : la démonstration obligatoire se fait en ligne de commande.** Le web se montre ensuite, en 1-2 minutes,
> comme une extension qui appelle **le même moteur** `src/`.

## 1. L'idée en une phrase

Le navigateur envoie une **requête HTTP** ; Flask choisit la fonction Python correspondante (**route**) ; cette
fonction appelle le moteur (`src/`), puis **Jinja2** fabrique la page HTML renvoyée au navigateur.

```text
Navigateur ──HTTP──► waitress (serveur) ──► Flask (web/app.py) ──► route (web/routes.py)
                                                                      │
                                       web/services.py ◄──────────────┘
                                              │  appelle
                                              ▼
                                  src/ (inventory, supervision, logs, incidents, rapports)
                                              │
                  page HTML ◄── Jinja2 (web/templates/*.html) ◄─ résultats
```

## 2. Vocabulaire

| Mot | Explication simple | Dans Sentinel |
|---|---|---|
| **Flask** | petite bibliothèque Python pour créer un site web | `web/app.py` `create_app` (l. 54) |
| **Route** | association « adresse + méthode → fonction Python » | `@app.get("/incidents")` (`routes.py` l. 306) |
| **GET** | lire une page, ne modifie rien | toutes les pages (`/`, `/inventaire`, `/supervision`…) |
| **POST** | envoyer un formulaire qui **modifie** quelque chose | `/supervision/lancer`, `/alertes/<id>/incident`, `/incidents/<id>/statut`… |
| **Jinja2** | moteur de gabarits : HTML + `{{ variable }}`, `{% for %}` | `web/templates/` ; ex. `supervision.html` l. 66-70 (boucle sur les résultats) |
| **Échappement** | Jinja2 transforme `<` en `&lt;` : un nom de fichier piégé ne devient pas du code | automatique ; test `test_path_traversal_and_markup_in_file_name_are_neutralised` |
| **CSRF** | attaque où un autre site fait envoyer un formulaire à votre insu | jeton secret dans chaque formulaire, vérifié (`app.py` l. 76-81) |
| **WSGI / waitress** | norme qui relie un serveur web à une application Python ; waitress est ce serveur | `wsgi.py` : `waitress-serve --listen=127.0.0.1:8080 wsgi:app` |

## 3. Les routes principales (`web/routes.py`)

| Méthode | Adresse | Ligne | Effet |
|---|---|---|---|
| GET | `/` | 64 | tableau de bord |
| POST | `/jeu` | 94 | changer de jeu de données |
| GET | `/sources` · POST `/sources/importer` · POST `/sources/<id>/activer` | 107 · 116 · 154 | import de fichiers |
| GET | `/inventaire` | 172 | inventaire (filtre `?environnement=`) |
| GET / POST | `/supervision` · `/supervision/lancer` | 183 · 203 | voir / lancer la supervision |
| GET / POST | `/analyse` · `/analyse/lancer` · `/analyse/enregistrer` | 215 · 234 · 244 | analyser, enregistrer les alertes |
| GET / POST | `/alertes` · `/alertes/<alert_id>/incident` | 265 · 286 | alertes, conversion en incident |
| GET / POST | `/incidents` · `/incidents/<id>` · `/incidents/<id>/statut` | 306 · 317 · 325 | incidents et transitions |
| GET / POST | `/rapports` · `/rapports/generer` · `/rapports/<name>` | 350 · 360 · 368 | rapports |
| GET | `/historique` | 377 | 50 dernières opérations |
| GET / POST | `/parametres` | 386 · 392 | seuils R1/R2 du jeu actif |

### Exemple complet : changer le statut d'un incident (`routes.py` l. 325-348, extrait)

```python
@app.post("/incidents/<incident_id>/statut")
@exclusif
def changer_statut(incident_id):
    if not INCIDENT_ID.match(incident_id):            # ^INC-\d{4}$ : on refuse tout identifiant mal formé
        abort(404, "Identifiant d'incident invalide.")
    ...
    items = inc.load_incidents(cfg.incidents_path)        # moteur : relire
    try:
        inc.change_status(items, incident_id, IncidentStatus(status_text), datetime.now(timezone.utc), comment)
    except SentinelError as exc:                          # transition interdite → message, pas de plantage
        journaliser("Changement de statut", str(exc), succes=False)
        return repondre(str(exc), "error", cible)
    inc.save_incidents(items, cfg.incidents_path)         # moteur : sauvegarde atomique
```

On retrouve **exactement** les fonctions de la fiche 05 (`change_status`, `save_incidents`) : la règle
OPEN → IN_PROGRESS → RESOLVED n'est écrite **qu'une fois**, dans `src/`.

## 4. Sécurité (adaptée à un outil interne de TP)

| Mesure | Où | Pourquoi |
|---|---|---|
| Jeton CSRF sur tout POST, comparé avec `secrets.compare_digest` | `app.py` l. 65-81 | empêche un autre site de déclencher une action |
| Cookie de session `HttpOnly`, `SameSite=Strict` | `app.py` l. 60 | le cookie n'est ni lisible par JavaScript ni envoyé par un autre site |
| Taille max 16 Kio (1 Mio + 64 Kio pour l'import) | `app.py` l. 28-29, 70-74 | limite les envois abusifs |
| En-têtes : CSP sans script/style en ligne, `X-Frame-Options: DENY`, `nosniff` | `app.py` l. 83-91 | limite les injections et l'intégration dans une autre page |
| Erreur imprévue → page 500 générique, aucun détail | `app.py` l. 128-133 | ne pas divulguer de chemin ou de trace |
| Fichiers importés : extension contrôlée, UTF-8, pas de NUL, **nom généré** (uuid), jamais exécutés | `imports.py` l. 55-95 | aucune traversée de chemin, `data/` jamais modifié |
| Identifiants vérifiés par regex avant usage | `routes.py` l. 27-29 | 404 propre au lieu d'erreurs |

## 5. Les jeux de données et l'isolation

| Jeu | Fichiers d'entrée | Résultats rangés dans |
|---|---|---|
| Démonstration | `config.web.json` → `data/` | `out/web/jeux/demo/` |
| Inédit | `donnees_inedites/config.json` | `out/web/jeux/inedit/` |
| Importé | 3 fichiers **activés** dans « Sources » | `out/web/jeux/import-<empreinte>/` |

- Le jeu actif est mémorisé dans `out/web/etat.json` (`jeux.choisir`, l. 56-65).
- Chaque jeu a ses propres alertes, incidents, rapports et seuils (`jeux.charger`, l. 105-112) : changer de jeu
  ne mélange rien (test `test_results_are_isolated_per_dataset`).
- Les données web (`out/web/`) sont **séparées** de celles de la CLI (`out/`).

## 6. Actualisation et « obsolescence »

- Les boutons (« Lancer la supervision », « Actualiser les résultats ») envoient un POST. Avec JavaScript
  (`web/static/app.js`), la requête porte l'en-tête `X-Requested-With: fetch` et la réponse est du **JSON**
  (`routes.repondre`, l. 45-50) : la page se met à jour sans rechargement complet. Sans JavaScript : redirection classique.
- Chaque exécution enregistre une **empreinte SHA-256** du contenu des fichiers d'entrée (`jeux.empreinte_fichiers`,
  l. 131-136) et, pour l'analyse, les seuils. Si un fichier ou un seuil change ensuite, le résultat est marqué
  **obsolète** (`services.derniere_analyse`, l. 147-156) et l'enregistrement des alertes est refusé tant qu'on
  n'a pas relancé (`services.enregistrer_alertes`, l. 163-176).

## 7. Accès concurrents

waitress traite plusieurs requêtes en parallèle (threads). `web/stockage.py` définit un **verrou réentrant**
`VERROU = threading.RLock()` (l. 23) et le décorateur `@exclusif` (l. 26-34) : une seule écriture à la fois ;
chaque écriture reste atomique (`write_json_atomic` du moteur). Limite : **un seul processus** serveur.

## 8. Où tourne quoi ? (ne pas confondre)

| Élément | Ce que c'est | Qui s'en occupe |
|---|---|---|
| **GitHub** (`KxlSys/Sentinel`) | hébergement du **code** et des versions (tags, releases), CI | l'équipe (Git) |
| **White Devils** | le **serveur** de l'équipe où l'interface web est déployée | Muse IA (déploiement) ; Claude n'y intervient pas |
| **Votre navigateur** | le **client** qui affiche les pages | l'utilisateur |
| **Votre PC** | peut aussi faire tourner Sentinel **en local** (CLI, ou web sur `127.0.0.1`) | chaque membre |

Le code sur GitHub ne « tourne » pas : il faut le télécharger et l'exécuter sur une machine (PC ou serveur).

## 9. Lancer le web en local (solution de secours hors ligne)

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows   (Linux/macOS : source .venv/bin/activate)
python -m pip install -r requirements.txt
python wsgi.py                    # serveur de développement, http://127.0.0.1:8080, accessible seulement depuis ce PC
```

Aucun accès Internet n'est nécessaire une fois les paquets installés (CSS, JS et graphiques sont locaux).
**À faire la veille** : installer le `.venv` sur le PC de démonstration.

## 10. Questions probables

1. « Le web remplace-t-il la CLI ? » → Non : extension facultative, même moteur, CLI obligatoire et sans dépendance.
2. « Pourquoi GET pour lire, POST pour modifier ? » → un GET peut être rejoué ou préchargé ; une action doit être
   volontaire et protégée par CSRF.
3. « Pourquoi le verrou ? » → deux requêtes simultanées pourraient lire puis réécrire le même fichier et perdre
   une modification.
4. « Que voit l'utilisateur si un fichier importé est invalide ? » → il est **rejeté**, supprimé, et les données
   actives ne changent pas (test `test_invalid_file_is_rejected_and_never_replaces_active_data`).
   Depuis la v1.2.1, un port `²` donne une anomalie et non une erreur 500 ; une erreur imprévue de validation ne
   laisse aucun fichier orphelin (ANO-AUDIT-002, fiche 02 §9).
