"""Tests structurels : dépendances entre modules et jeux de données.

1. Les modules de src/ n'importent que les modules autorisés (pas de cycle,
   responsabilités séparées). Vérifié par analyse du code (module ast),
   sans exécuter les modules.
2. Les fichiers de données de démonstration ont un format lisible.
"""

from __future__ import annotations

import ast
import csv
import json
import unittest

from tests._helpers import ROOT

#: Dépendances internes autorisées (voir docs/architecture.md).
ALLOWED_INTERNAL_IMPORTS: dict[str, set[str]] = {
    "exceptions": set(),
    "models": set(),
    "config": {"models", "exceptions"},
    "inventory": {"models", "exceptions"},
    "supervision": {"models", "exceptions"},
    "logs": {"models", "exceptions"},
    "incidents": {"models", "exceptions"},
    "rapports": {"models", "exceptions", "incidents"},
}

PROJECT_MODULES = set(ALLOWED_INTERNAL_IMPORTS)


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


class ArchitectureTest(unittest.TestCase):
    def test_every_expected_module_exists(self):
        for name in PROJECT_MODULES:
            with self.subTest(module=name):
                self.assertTrue((ROOT / "src" / f"{name}.py").is_file())

    def test_modules_respect_allowed_dependencies(self):
        for name, allowed in ALLOWED_INTERNAL_IMPORTS.items():
            with self.subTest(module=name):
                source = (ROOT / "src" / f"{name}.py").read_text(encoding="utf-8")
                forbidden = internal_imports(source) - allowed
                self.assertEqual(forbidden, set(), f"src/{name}.py importe des modules non autorisés")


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
        import re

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
