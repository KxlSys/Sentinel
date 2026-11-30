"""Interface web d'ASSR Sentinel (facultative, v1.1).

Elle réutilise le moteur Python de ``src/`` sans le modifier. La ligne de commande
(``main.py``) reste l'interface obligatoire et fonctionne sans ce paquet.
"""

from .app import create_app

__all__ = ["create_app"]
