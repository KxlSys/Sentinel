"""Tests structurels : organisation du code et jeux de données.

Vérifie par analyse du code source (module ast, sans exécuter les modules) :
1. les dépendances entre modules de src/ (pas de cycle, responsabilités séparées) ;
2. l'absence de print() et input() dans src/ (l'interface est le rôle de main.py) ;
3. qu'aucun module ne porte le nom d'un module de la bibliothèque standard ;
puis, en exécutant :
4. que l'import des modules ne produit aucun effet visible (aucun affichage) ;
5. la cohérence de la version et le format des données de démonstration.
"""

from __future__ import annotations

import ast
import csv
import json
import re
import subprocess
import sys
import tomllib
import unittest

from tests._helpers import ROOT
from src import __version__

#: Dépendances internes autorisées (voir docs/architecture.md).
ALLOWED_INTERNAL_IMPORTS: dict[str, set[str]] = {
    "exceptions": set(),
    "models": set(),
    "config": {"models", "exceptions"},
    "affichage": {"models"},
    "inventory": {"models", "exceptions"},
    "supervision": {"models", "exceptions"},
    "logs": {"models", "exceptions"},
    "incidents": {"models", "exceptions"},
    "rapports": {"models", "exceptions", "incidents"},
    # Couche interface : assemble tous les modules et affiche les résultats.
    "commandes": {"models", "exceptions", "config", "affichage", "inventory", "supervision", "logs",
                  "incidents", "rapports"},
}

#: Seul module de src/ autorisé à dialoguer avec l'utilisateur (print / input).
INTERFACE_MODULES = {"commandes"}

PROJECT_MODULES = set(ALLOWED_INTERNAL_IMPORTS)


def _source(name: str) -> str:
    return (ROOT / "src" / f"{name}.py").read_text(encoding="utf-8")


def internal_imports(source: str) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if node.level > 0:  # import relatif : from .models import X  /  from . import models
                names = [module] if module else [alias.name for alias in node.names]
            elif module.startswith("src."):
                names = [module.removeprefix("src.")]
            elif module == "src":
                names = [alias.name for alias in node.names]
            else:
                names = []
            found.update(n.split(".")[0] for n in names if n.split(".")[0] in PROJECT_MODULES)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith("src."):
                    found.add(alias.name.removeprefix("src.").split(".")[0])
    return found


def called_builtins(source: str) -> set[str]:
    return {
        node.func.id
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }


class ArchitectureTest(unittest.TestCase):
    def test_every_expected_module_exists(self):
        actual = {path.stem for path in (ROOT / "src").glob("*.py")} - {"__init__"}
        self.assertEqual(actual, PROJECT_MODULES, "module ajouté ou supprimé : mettre à jour docs/architecture.md")

    def test_modules_respect_allowed_dependencies(self):
        for name, allowed in ALLOWED_INTERNAL_IMPORTS.items():
            with self.subTest(module=name):
                forbidden = internal_imports(_source(name)) - allowed
                self.assertEqual(forbidden, set(), f"src/{name}.py importe des modules non autorisés")

    def test_business_modules_never_print_nor_ask_input(self):
        for name in PROJECT_MODULES - INTERFACE_MODULES:
            with self.subTest(module=name):
                self.assertEqual(called_builtins(_source(name)) & {"print", "input"}, set())

    def test_no_module_shadows_the_standard_library(self):
        names = PROJECT_MODULES | {"main", "src", "tests"}
        self.assertEqual(names & set(sys.stdlib_module_names), set())

    def test_imports_have_no_visible_side_effect(self):
        modules = ", ".join(["main", *(f"src.{name}" for name in sorted(PROJECT_MODULES))])
        proc = subprocess.run(
            [sys.executable, "-c", f"import {modules}"],
            capture_output=True, text=True, cwd=ROOT, timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual((proc.stdout, proc.stderr), ("", ""))

    def test_discovery_from_root_works_without_flask(self):
        """ANO-AUDIT-001 : « python -m unittest » (découverte depuis la racine) ne doit pas
        échouer à l'import du paquet web quand Flask est absent. Flask est masqué ici
        (sys.modules['flask'] = None) pour simuler un poste sans l'interface web."""
        script = (
            "import sys, unittest\n"
            "sys.modules['flask'] = None\n"
            "import web\n"
            "loader = unittest.TestLoader()\n"
            "loader.discover('.', top_level_dir='.')\n"
            "print(len(loader.errors))\n"
            "for erreur in loader.errors: print(erreur)\n"
        )
        proc = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, cwd=ROOT, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), "0", proc.stdout)

    def test_main_runs_only_under_name_guard(self):
        tree = ast.parse((ROOT / "main.py").read_text(encoding="utf-8"))
        top_level_calls = [node for node in tree.body if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)]
        self.assertEqual(top_level_calls, [], "main.py ne doit rien exécuter hors du bloc if __name__ == '__main__'")
        self.assertTrue(
            any(isinstance(node, ast.If) and "__name__" in ast.unparse(node.test) for node in tree.body)
        )

    def test_version_is_consistent(self):
        pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(pyproject["project"]["version"], __version__)


class DemoDataTest(unittest.TestCase):
    def test_json_files_are_valid(self):
        for path in [ROOT / "config.json", *sorted((ROOT / "data").glob("*.json"))]:
            with self.subTest(file=path.name):
                json.loads(path.read_text(encoding="utf-8"))

    def test_inventory_csv_has_documented_header(self):
        with (ROOT / "data" / "inventory.csv").open(encoding="utf-8", newline="") as handle:
            header = next(csv.reader(handle))
        self.assertEqual(header, ["machine_id", "name", "ip", "environment", "service_name", "port", "timeout"])

    def test_demo_data_uses_documentation_ip_ranges_only(self):
        """Données fictives : seules les plages RFC 5737 (192.0.2/24, 198.51.100/24, 203.0.113/24)."""
        allowed = ("192.0.2.", "198.51.100.", "203.0.113.")
        for path in sorted((ROOT / "data").iterdir()):
            text = path.read_text(encoding="utf-8")
            for ip in re.findall(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", text):
                parts = [int(p) for p in ip.split(".")]
                if all(p <= 255 for p in parts):  # les IP volontairement invalides sont ignorées ici
                    with self.subTest(file=path.name, ip=ip):
                        self.assertTrue(ip.startswith(allowed), f"{ip} n'est pas dans une plage de documentation")


if __name__ == "__main__":
    unittest.main()
