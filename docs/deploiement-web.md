# Déploiement de l'interface web (v1.2.1) — procédure

Interface web **facultative** : la ligne de commande (`python3 main.py`) reste l'interface obligatoire et
n'a besoin d'aucune dépendance. Ce document décrit une installation simple, sans privilège administrateur,
sans Docker, sans base de données et **sans exposition publique**.

> Rôles : le déploiement sur le serveur de l'équipe est réalisé **par Muse IA** à partir de ce document.
> Le développeur ne se connecte pas au serveur.

## 1. Dépendances

| Paquet | Version | Rôle |
|---|---|---|
| Flask | 3.1.3 | application web (routes, gabarits Jinja2, sessions signées) |
| waitress | 3.0.2 | serveur WSGI de production, en Python pur (Linux, Windows, macOS) |

Inchangées depuis la v1.1. Déclarées dans `requirements.txt` (versions figées) et dans `pyproject.toml`
(`[project.optional-dependencies] web`). Prérequis : Python 3.11 ou plus. Aucune bibliothèque JavaScript ni
ressource externe : l'interface fonctionne hors ligne.

## 2. Installation ou mise à jour (dans le dossier du projet)

```bash
cd ~/projects/Sentinel
git fetch --tags origin
git checkout v1.2.1            # version publiée
python3 -m venv .venv          # si l'environnement n'existe pas encore
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests   # attendu : 223 tests, tous réussis (180 sans Flask)
```

Si `python3 -m venv` échoue (paquet `python3-venv` absent sur Debian / Ubuntu) **et sans droit administrateur** :

```bash
curl -fsSLo /tmp/virtualenv.pyz https://bootstrap.pypa.io/virtualenv.pyz
python3 /tmp/virtualenv.pyz .venv
```

Ne pas installer avec `pip --break-system-packages` : l'environnement virtuel isole Flask du système.

**Mise à jour depuis la v1.1** : arrêter l'ancien processus (§ 5) **avant** le `git checkout`, sauvegarder
`out/web/` (`cp -a out/web ~/sentinel-web-v11-sauvegarde`), puis relancer. Au premier affichage, la v1.2
**copie** les alertes, incidents et réglages de la v1.1 (`out/web/alerts.json`, `incidents.json`,
`parametres.json`) dans le jeu de démonstration (`out/web/jeux/demo/`) ; les fichiers d'origine sont conservés
et l'opération apparaît dans l'historique (« Reprise des données v1.1 »).

## 3. Paramètres

| Paramètre | Obligatoire | Valeur |
|---|---|---|
| `SENTINEL_SECRET_KEY` | **oui** en production | clé aléatoire longue (signature des sessions et jetons CSRF) ; sans elle, une clé temporaire est générée et les sessions sont perdues à chaque redémarrage |
| `SENTINEL_CONFIG` | non | configuration web ; défaut : `config.web.json` du projet |
| Adresse d'écoute | — | **`127.0.0.1`** (accès local ou par tunnel SSH) ; ne jamais écouter sur `0.0.0.0` |
| Port proposé | — | **8765** (à vérifier libre : `ss -lnt \| grep 8765`) |

Le fichier de paramètres de la v1.1 (`~/.config/sentinel-web.env`) reste valable. Sinon, le créer **hors du
dépôt**, lisible par son seul propriétaire :

```bash
mkdir -p ~/.config
umask 077
printf 'SENTINEL_SECRET_KEY=%s\n' "$(python3 -c 'import secrets; print(secrets.token_hex(32))')" > ~/.config/sentinel-web.env
```

### Données de l'interface web (`out/web/`, ignoré par Git)

```text
out/web/
├── etat.json                 jeu de données actif (démonstration, inédites ou importées)
├── historique.json           50 dernières opérations
├── imports/
│   ├── registre.json         fichiers importés : nom d'origine, type, taille, date, validation, anomalies
│   └── fichiers/             fichiers importés VALIDES, sous un nom généré (ex. 3fa2c1d09b7e.csv)
└── jeux/<jeu>/               résultats d'UN jeu : alerts.json, incidents.json, supervision.json,
                              analyses.json, parametres.json, rapports/
```

Les dossiers `data/` et `donnees_inedites/` ne sont jamais modifiés. Sauvegarde : copier `out/web/`.

**Limites d'envoi** : 1 Mio par fichier importé (texte UTF-8 ; extensions `.csv`, `.json`, `.log`, `.txt`) ;
16 Kio pour toutes les autres requêtes. Si un proxy est placé devant waitress plus tard, autoriser au moins
1,1 Mio sur `/sources/importer`.

## 4. Lancement (serveur WSGI waitress)

```bash
cd ~/projects/Sentinel
set -a; . ~/.config/sentinel-web.env; set +a
nohup .venv/bin/waitress-serve --listen=127.0.0.1:8765 --threads=4 wsgi:app > ~/sentinel-web.log 2>&1 &
echo $! > ~/sentinel-web.pid
```

**Un seul processus** waitress (plusieurs fils sont possibles : les écritures sont protégées par un verrou
interne au processus). Ne pas lancer deux instances sur le même dossier `out/web/`.

Vérification : `curl -sI http://127.0.0.1:8765/ | head -1` → `HTTP/1.1 200 OK`.

Consulter l'interface depuis un poste autorisé, **sans ouvrir de port**, par un tunnel SSH (ou par l'accès
privé déjà en place, sans le modifier) :

```bash
ssh -N -L 8765:127.0.0.1:8765 <utilisateur>@<serveur>
# puis ouvrir http://127.0.0.1:8765 dans le navigateur du poste
```

Sous Windows (poste de développement) : `.venv\Scripts\python -m waitress --listen=127.0.0.1:8765 wsgi:app`.
Ne jamais utiliser le serveur de développement Flask (`python wsgi.py`) en production.

## 5. Arrêt et redémarrage

```bash
kill "$(cat ~/sentinel-web.pid)" && rm -f ~/sentinel-web.pid     # arrêt propre (SIGTERM)
```

Redémarrer = refaire l'étape 4. Aucun service système n'est créé : après un redémarrage du serveur, relancer
manuellement. Le jeu actif, les imports, les résultats et l'historique sont relus au démarrage.

## 6. Recette après déploiement (navigateur seul, ≈ 10 minutes)

| # | Action | Résultat attendu |
|---|---|---|
| 1 | Ouvrir `/` | en-tête « Jeu actif : Données de démonstration » ; `curl -sI` montre `Content-Security-Policy` et `X-Frame-Options: DENY` |
| 2 | « Lancer la supervision » | message « 7 service(s) contrôlé(s) — 4 UP, 2 DOWN, 1 ERROR, disponibilité 57 % » ; KPI mis à jour sans rechargement |
| 3 | Analyse SSH → « Lancer l'analyse » puis « Enregistrer les alertes » | 41 lignes, 34 événements, 4 alertes ; second enregistrement : 0 nouvelle |
| 4 | Alertes → « Créer l'incident » ; incident → IN_PROGRESS | INC-0001, historique de l'incident à 2 lignes |
| 5 | Sélecteur d'en-tête → « Données inédites », puis « Actualiser les résultats » | 4 machines, 3 UP / 2 DOWN / 2 ERROR (43 %), 21 événements, 2 alertes ; alertes de la démonstration absentes |
| 6 | Sources de données : importer les 3 fichiers de `exemples_import/` (types : inventaire, scénario, journal SSH) et `invalide-scenario.json` | 3 fichiers « valide », le 4ᵉ « rejeté » (JSON invalide) et non activable |
| 7 | Activer les 3 fichiers valides, « Utiliser les données importées », « Actualiser les résultats » | 3 machines, 3 UP / 1 DOWN / 1 ERROR (60 %), 13 événements, 3 alertes |
| 8 | Rapports → « Générer les rapports » → « Télécharger » | `resume.txt` cite 203.0.113.77, pas 203.0.113.45 |
| 9 | Historique | toutes les opérations, avec succès / échec |
| 10 | Arrêter puis relancer waitress (§ 5, § 4), recharger `/` | même jeu actif, mêmes indicateurs, même historique |

Les fichiers à importer se trouvent dans le dépôt (`exemples_import/`) ; les télécharger depuis GitHub sur le
poste du navigateur si nécessaire. Contrôles complémentaires : `ss -lnt | grep 8765` (écoute sur `127.0.0.1`
uniquement) et `python3 main.py --version` (la ligne de commande fonctionne toujours, `ASSR Sentinel 1.2.1`).

## 7. Retour arrière

Arrêter (§ 5), `git checkout v1.2.0` (ou `v1.1.0`), relancer (§ 4). En cas de retour vers la v1.1.0, celle-ci relit `out/web/alerts.json`, `incidents.json` et
`parametres.json`, conservés intacts par la reprise ; les données créées avec la v1.2 restent dans
`out/web/jeux/`, `imports/` et `historique.json`, ignorées par la v1.1.

La reprise des données v1.1 n'a lieu **qu'une fois** (c'est ce qui évite les doublons) : ce qui serait saisi
dans la v1.1 après un retour arrière n'est pas recopié en revenant à la v1.2. Pour un essai de retour arrière,
restaurer plutôt la sauvegarde de `out/web/` faite au § 2.

## 8. Limites

- Pas d'authentification des utilisateurs : l'accès est limité par l'écoute locale et le tunnel SSH.
  Ne pas exposer l'interface sur Internet.
- Un seul processus doit écrire dans `out/web/` (verrou interne au processus, pas de verrou entre processus).
- Les fichiers importés sont des données **fictives** de démonstration ; ils ne sont jamais exécutés.
- Mémoire : vérifier la mémoire disponible (`free -h`) sur un petit serveur, puis l'occupation réelle du
  processus après lancement : `ps -o rss=,cmd= -p "$(cat ~/sentinel-web.pid)"` (en kilo-octets).
