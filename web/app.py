"""Application Flask d'ASSR Sentinel : création de l'application, sécurité et pages d'erreur.

Les pages et les actions sont dans ``routes.py``.

Sécurité (adaptée à un outil interne) :
- toute action qui modifie des données est un POST protégé par un jeton CSRF ;
- taille des requêtes limitée à 16 Kio, sauf l'import de fichiers (1 Mio par fichier) ;
- en-têtes HTTP restrictifs (CSP sans script ni style en ligne, pas d'intégration en iframe) ;
- les données web (out/web/) sont séparées des données de la ligne de commande (out/).
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.exceptions import HTTPException

from src import __version__
from src.exceptions import AlertNotFoundError, IncidentNotFoundError, SentinelError

from . import imports, jeux

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "config.web.json"
LIMITE_REQUETE = 16 * 1024                              # formulaires ordinaires
LIMITE_IMPORT = imports.MAX_OCTETS + 64 * 1024           # fichier de 1 Mio + enveloppe multipart

#: Messages en français pour les erreurs HTTP levées sans message précis.
HTTP_MESSAGES = {
    400: "Requête invalide.",
    403: "Accès refusé.",
    404: "Page introuvable.",
    405: "Méthode non autorisée : cette action s'utilise depuis le bouton de la page.",
    413: "Requête trop volumineuse.",
}

PAGES = [  # (endpoint, libellé, icône) — menu latéral
    ("dashboard", "Tableau de bord", "grid"),
    ("sources", "Sources de données", "upload"),
    ("inventaire", "Inventaire", "server"),
    ("supervision", "Supervision", "activity"),
    ("analyse", "Analyse SSH", "terminal"),
    ("alertes", "Alertes", "bell"),
    ("incidents", "Incidents", "shield"),
    ("rapports", "Rapports", "file"),
    ("historique", "Historique", "clock"),
    ("parametres", "Paramètres R1 / R2", "sliders"),
]


def create_app(config_path: str | Path | None = None, secret_key: str | None = None) -> Flask:
    app = Flask(__name__)
    app.config["SENTINEL_CONFIG"] = Path(config_path or os.environ.get("SENTINEL_CONFIG") or DEFAULT_CONFIG).resolve()
    # Clé de signature des sessions : à fournir en production (SENTINEL_SECRET_KEY). À défaut, une clé
    # aléatoire est générée : les sessions (et jetons CSRF) sont alors perdues à chaque redémarrage.
    app.secret_key = secret_key or os.environ.get("SENTINEL_SECRET_KEY") or secrets.token_hex(32)
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict",
                      MAX_CONTENT_LENGTH=LIMITE_REQUETE)

    # ---------------- Sécurité ----------------

    def csrf_token() -> str:
        if "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe(32)
        return session["csrf"]

    @app.before_request
    def limite_import():
        # Seule la route d'import accepte un fichier ; les autres gardent la limite de 16 Kio.
        if request.endpoint == "importer":
            request.max_content_length = LIMITE_IMPORT

    @app.before_request
    def check_csrf():
        if request.method == "POST":
            sent = request.form.get("csrf_token", "")
            if not sent or not secrets.compare_digest(sent, session.get("csrf", "")):
                abort(400, "Jeton de sécurité (CSRF) absent ou invalide : rechargez la page.")

    @app.after_request
    def security_headers(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
            "connect-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'self'")
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    def jeu_actif():
        """Jeu de données actif, calculé une fois par requête."""
        if "jeu" not in g:
            g.jeu = jeux.actif(app.config["SENTINEL_CONFIG"])
        return g.jeu

    app.extensions["sentinel_jeu"] = jeu_actif

    def jeu_entete():
        try:
            return jeu_actif()
        except SentinelError:
            return None  # la page d'erreur s'affiche quand même

    # Variables globales des gabarits (visibles aussi dans les macros importées de _macros.html).
    app.jinja_env.globals.update(csrf_token=csrf_token, pages=PAGES, version=__version__, jeu_entete=jeu_entete,
                                 options_jeux=lambda: jeux.options(app.config["SENTINEL_CONFIG"]))

    # ---------------- Erreurs ----------------

    @app.errorhandler(SentinelError)
    def sentinel_error(exc):
        # Identifiant inexistant : 404 ; fichier absent ou invalide, autre erreur métier : 400.
        code = 404 if isinstance(exc, (IncidentNotFoundError, AlertNotFoundError)) else 400
        return render_template("erreur.html", title=f"Erreur {code}", message=str(exc)), code

    @app.errorhandler(HTTPException)
    def http_error(exc):
        if exc.code == 413 and request.endpoint == "importer":
            flash(f"Fichier trop volumineux : {imports.MAX_OCTETS // 1024} Kio au maximum.", "error")
            return redirect(url_for("sources"))
        # Toutes les erreurs HTTP (400, 403, 404, 405...) : page Sentinel en français.
        message = HTTP_MESSAGES.get(exc.code) if exc.description == type(exc).description else exc.description
        return render_template("erreur.html", title=f"Erreur {exc.code}", message=message or exc.description), exc.code

    @app.errorhandler(500)
    def server_error(exc):
        # Erreur imprévue : message générique, aucun détail technique envoyé au navigateur
        # (la trace complète est écrite dans le journal du serveur).
        return render_template("erreur.html", title="Erreur 500",
                               message="Erreur interne inattendue. L'incident a été consigné dans le journal du serveur."), 500

    from .routes import enregistrer_routes
    enregistrer_routes(app)
    return app
