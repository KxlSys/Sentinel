"""Point d'entrée WSGI de l'interface web (facultative) d'ASSR Sentinel.

Production (serveur WSGI waitress, multiplateforme) :
    waitress-serve --listen=127.0.0.1:8080 wsgi:app

Variables d'environnement :
    SENTINEL_SECRET_KEY  clé de signature des sessions (obligatoire en production, longue et aléatoire)
    SENTINEL_CONFIG      configuration web (défaut : config.web.json à côté de ce fichier)

Développement uniquement (serveur de test Flask, jamais exposé) :
    python wsgi.py
"""

from web import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8080, debug=False)
