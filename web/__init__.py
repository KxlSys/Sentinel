"""Interface web d'ASSR Sentinel (facultative, depuis la v1.1 ; interactive depuis la v1.2).

Elle réutilise le moteur Python de ``src/`` sans le modifier. La ligne de commande
(``main.py``) reste l'interface obligatoire et fonctionne sans ce paquet.
"""

__all__ = ["create_app"]


def create_app(*args, **kwargs):
    """Crée l'application Flask. L'import de Flask est fait ici, à l'appel, et non à
    l'import du paquet : « python -m unittest » peut ainsi parcourir le projet sans
    Flask installé (ANO-AUDIT-001)."""
    from .app import create_app as _create_app

    return _create_app(*args, **kwargs)
