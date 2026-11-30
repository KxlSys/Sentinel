# Déploiement de l'interface web (v1.1) — procédure

Interface web **facultative** : la ligne de commande (`python3 main.py`) reste l'interface obligatoire et
n'a besoin d'aucune dépendance. Ce document décrit une installation simple, sans privilège administrateur,
sans Docker, sans base de données et **sans exposition publique**.

## 1. Dépendances

| Paquet | Version | Rôle |
|---|---|---|
| Flask | 3.1.0 | application web (routes, gabarits Jinja2, sessions signées) |
| waitress | 3.0.2 | serveur WSGI de production, en Python pur (Linux, Windows, macOS) |

Déclarées dans `requirements.txt` (versions figées) et dans `pyproject.toml` (`[project.optional-dependencies] web`).
Prérequis : Python 3.11 ou plus. Aucune bibliothèque JavaScript ni ressource externe : l'interface fonctionne hors ligne.

## 2. Installation (dans le dossier du projet)

```bash
cd ~/projects/Sentinel
git fetch --tags origin
git checkout v1.1.0            # version publiée après validation (avant : la branche feature/web-interface)
python3 -m venv .venv          # environnement isolé, propre au projet
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests   # tests attendus : tous réussis
```

Si `python3 -m venv` échoue (paquet `python3-venv` absent sur Debian / Ubuntu) **et sans droit administrateur** :

```bash
curl -fsSLo /tmp/virtualenv.pyz https://bootstrap.pypa.io/virtualenv.pyz
python3 /tmp/virtualenv.pyz .venv
```

Ne pas installer avec `pip --break-system-packages` : l'environnement virtuel isole Flask du système.

## 3. Paramètres

| Paramètre | Obligatoire | Valeur |
|---|---|---|
| `SENTINEL_SECRET_KEY` | **oui** en production | clé aléatoire longue (signature des sessions et jetons CSRF) ; sans elle, une clé temporaire est générée et les sessions sont perdues à chaque redémarrage |
| `SENTINEL_CONFIG` | non | configuration web ; défaut : `config.web.json` du projet |
| Adresse d'écoute | — | **`127.0.0.1`** (accès local ou par tunnel SSH) ; ne jamais écouter sur `0.0.0.0` |
| Port proposé | — | **8765** (à vérifier libre : `ss -lnt \| grep 8765`) |

Créer le fichier de paramètres **hors du dépôt**, lisible par son seul propriétaire :

```bash
mkdir -p ~/.config
umask 077
printf 'SENTINEL_SECRET_KEY=%s\n' "$(python3 -c 'import secrets; print(secrets.token_hex(32))')" > ~/.config/sentinel-web.env
```

Données de l'interface web : `out/web/` (alertes, incidents, rapports, réglages R1 / R2). Elles sont séparées
des données de la ligne de commande (`out/`) et ignorées par Git. Sauvegarde : copier `out/web/`.

## 4. Lancement (serveur WSGI waitress)

```bash
cd ~/projects/Sentinel
set -a; . ~/.config/sentinel-web.env; set +a
nohup .venv/bin/waitress-serve --listen=127.0.0.1:8765 --threads=4 wsgi:app > ~/sentinel-web.log 2>&1 &
echo $! > ~/sentinel-web.pid
```

Vérification : `curl -sI http://127.0.0.1:8765/ | head -1` → `HTTP/1.1 200 OK`.

Consulter l'interface depuis un poste autorisé, **sans ouvrir de port**, par un tunnel SSH :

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
manuellement. Mise à jour : arrêter, `git fetch --tags && git checkout <nouvelle version>`,
`.venv/bin/python -m pip install -r requirements.txt`, tests, relancer.

## 6. Contrôles après déploiement

- `curl -sI http://127.0.0.1:8765/` : `200 OK` et en-têtes `Content-Security-Policy`, `X-Frame-Options: DENY`.
- Les 8 pages s'affichent ; « Enregistrer les alertes » sur Analyse SSH crée `out/web/alerts.json`.
- `ss -lnt | grep 8765` : écoute sur `127.0.0.1` uniquement.
- La ligne de commande fonctionne toujours : `python3 main.py --version`.

## 7. Limites

- Pas d'authentification des utilisateurs : l'accès est limité par l'écoute locale et le tunnel SSH.
  Ne pas exposer l'interface sur Internet.
- Une seule instance doit écrire dans `out/web/` (pas de verrou de fichier), comme pour la ligne de commande.
- Mémoire : vérifier la mémoire disponible (`free -h`) sur un petit serveur, puis l'occupation réelle du
  processus après lancement : `ps -o rss=,cmd= -p "$(cat ~/sentinel-web.pid)"` (en kilo-octets).
