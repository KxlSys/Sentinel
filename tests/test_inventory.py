"""Tests de src/inventory.py (F1) — cas T01 à T08 du plan de tests."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tests._helpers import ROOT, assert_contract
from src import inventory
from src.exceptions import InventoryError
from src.models import Environment


def machine(machine_id="m1", name="web", ip="192.0.2.1", environment="production", services=None):
    """Machine JSON valide, modifiable champ par champ."""
    if services is None:
        services = [{"name": "ssh", "port": 22, "timeout": 3}]
    return {"id": machine_id, "name": name, "ip": ip, "environment": environment, "services": services}


class InventoryTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def load(self, machines, name="inv.json"):
        path = self.folder / name
        path.write_text(json.dumps({"machines": machines}), encoding="utf-8")
        return inventory.load_inventory(path, 3.0)

    def codes(self, result):
        return [anomaly.code for anomaly in result.anomalies]


class ContractTest(unittest.TestCase):
    def test_public_functions_match_contract(self):
        assert_contract(self, inventory, {
            "load_inventory": ["path", "default_timeout_seconds"],
            "is_valid_ipv4": ["value"],
            "filter_by_environment": ["machines", "environment"],
        })


class DemoDataTest(unittest.TestCase):
    def test_t01_json_and_csv_demo_files_give_the_same_valid_machines(self):
        for name in ("inventory.json", "inventory.csv"):
            with self.subTest(file=name):
                result = inventory.load_inventory(ROOT / "data" / name, 3.0)
                self.assertEqual([m.machine_id for m in result.machines], ["srv-web-01", "srv-db-01", "srv-test-01"])

    def test_csv_service_without_timeout_gets_default(self):
        result = inventory.load_inventory(ROOT / "data" / "inventory.csv", 4.5)
        test01 = next(m for m in result.machines if m.machine_id == "srv-test-01")
        self.assertEqual(test01.services[0].timeout_seconds, 4.5)


class ValidationTest(InventoryTestCase):
    def test_t02_empty_inventory_is_not_an_error(self):
        result = self.load([])
        self.assertEqual((result.machines, result.anomalies), ([], []))

    def test_t03_duplicate_id_keeps_first_valid_occurrence(self):
        result = self.load([machine("m1", name="premier"), machine("m1", name="second")])
        self.assertEqual([m.name for m in result.machines], ["premier"])
        self.assertEqual(self.codes(result), ["DUPLICATE_ID"])

    def test_t03b_invalid_first_occurrence_does_not_block_the_id(self):
        result = self.load([machine("m1", ip="999.1.1.1"), machine("m1", name="valide")])
        self.assertEqual([m.name for m in result.machines], ["valide"])
        self.assertEqual(self.codes(result), ["INVALID_IP"])

    def test_t04_invalid_ipv4_rejects_machine(self):
        for ip in ("192.0.2.300", "10.0.0", "abc", "192.0.2.1 "):
            with self.subTest(ip=ip):
                self.assertEqual(self.codes(self.load([machine(ip=ip)])), ["INVALID_IP"])

    def test_t05_port_bounds(self):
        for port, valid in ((0, False), (1, True), (65535, True), (65536, False), (70000, False), (True, False)):
            with self.subTest(port=port):
                result = self.load([machine(services=[{"name": "s", "port": port}])])
                self.assertEqual(len(result.machines), 1 if valid else 0)

    def test_t05d_port_written_as_text_csv(self):
        """ANO-AUDIT-002 : « ² » est un chiffre Unicode que int() refuse ; il doit donner une
        anomalie, pas une exception, et les autres machines restent chargées."""
        cases = (("22", True), ("443", True), ("70000", False), ("0", False), ("-1", False),
                 ("²", False), ("", False), ("abc", False))
        for port, valid in cases:
            with self.subTest(port=port):
                path = self.folder / "inv.csv"
                path.write_text("machine_id,name,ip,environment,service_name,port,timeout\n"
                                f"m1,web,192.0.2.1,test,s,{port},3\n"
                                "m2,db,192.0.2.2,test,ssh,22,3\n", encoding="utf-8")
                result = inventory.load_inventory(path, 3.0)
                self.assertEqual([m.machine_id for m in result.machines], ["m1", "m2"] if valid else ["m2"])
                if not valid:
                    self.assertIn("INVALID_SERVICE", self.codes(result))

    def test_t05e_port_written_as_text_json(self):
        for port, valid in (("22", True), ("443", True), ("70000", False), ("²", False), ("", False), ("abc", False)):
            with self.subTest(port=port):
                result = self.load([machine("m1", services=[{"name": "s", "port": port}]), machine("m2")])
                self.assertEqual([m.machine_id for m in result.machines], ["m1", "m2"] if valid else ["m2"])

    def test_t05b_invalid_service_is_rejected_alone(self):
        result = self.load([machine(services=[{"name": "ssh", "port": 22}, {"name": "bad", "port": 70000}])])
        self.assertEqual([s.name for s in result.machines[0].services], ["ssh"])
        self.assertEqual(self.codes(result), ["INVALID_SERVICE"])

    def test_t05c_machine_without_valid_service_is_rejected(self):
        for services in ([], [{"name": "bad", "port": -1}]):
            with self.subTest(services=services):
                result = self.load([machine(services=services)])
                self.assertEqual(result.machines, [])
                self.assertIn("NO_VALID_SERVICE", self.codes(result))

    def test_t06_missing_field_rejects_machine_and_processing_continues(self):
        incomplete = machine("m1")
        del incomplete["name"]
        result = self.load([incomplete, machine("m2")])
        self.assertEqual([m.machine_id for m in result.machines], ["m2"])
        self.assertEqual(self.codes(result), ["MISSING_FIELD"])
        self.assertIn("name", result.anomalies[0].reason)

    def test_unknown_environment(self):
        self.assertEqual(self.codes(self.load([machine(environment="staging")])), ["INVALID_ENVIRONMENT"])

    def test_filter_by_environment(self):
        result = self.load([machine("p", environment="production"), machine("t", environment="test")])
        self.assertEqual([m.machine_id for m in inventory.filter_by_environment(result.machines, Environment.TEST)], ["t"])


class FileErrorsTest(InventoryTestCase):
    def test_t07_missing_file(self):
        with self.assertRaises(InventoryError) as ctx:
            inventory.load_inventory(self.folder / "absent.json", 3.0)
        self.assertIn("introuvable", str(ctx.exception))

    def test_t08_invalid_json(self):
        path = self.folder / "inv.json"
        path.write_text('{"machines": [', encoding="utf-8")
        with self.assertRaises(InventoryError) as ctx:
            inventory.load_inventory(path, 3.0)
        self.assertIn("JSON invalide", str(ctx.exception))

    def test_wrong_root_and_unknown_extension(self):
        (self.folder / "a.json").write_text("[]", encoding="utf-8")
        (self.folder / "a.txt").write_text("x", encoding="utf-8")
        for name in ("a.json", "a.txt"):
            with self.subTest(file=name), self.assertRaises(InventoryError):
                inventory.load_inventory(self.folder / name, 3.0)

    def test_file_with_bom_is_accepted(self):
        path = self.folder / "inv.json"
        path.write_bytes(b"\xef\xbb\xbf" + json.dumps({"machines": [machine()]}).encode("utf-8"))
        self.assertEqual(len(inventory.load_inventory(path, 3.0).machines), 1)

    def test_csv_same_id_with_other_attributes_is_a_duplicate(self):
        """Même identifiant, autre IP : doublon ; la première machine valide est conservée (comme en JSON)."""
        path = self.folder / "inv.csv"
        path.write_text("machine_id,name,ip,environment,service_name,port,timeout\n"
                        "m1,web,192.0.2.1,test,ssh,22,3\nm1,web,192.0.2.1,test,http,80,3\n"
                        "m1,doublon,192.0.2.99,test,ssh,22,3\n", encoding="utf-8")
        result = inventory.load_inventory(path, 3.0)
        self.assertEqual([(m.name, len(m.services)) for m in result.machines], [("web", 2)])
        self.assertEqual([a.code for a in result.anomalies], ["DUPLICATE_ID"])

    def test_csv_header_only_is_an_empty_inventory(self):
        path = self.folder / "vide.csv"
        path.write_text("machine_id,name,ip,environment,service_name,port,timeout\n", encoding="utf-8")
        result = inventory.load_inventory(path, 3.0)
        self.assertEqual((result.machines, result.anomalies), ([], []))

    def test_csv_missing_column(self):
        path = self.folder / "inv.csv"
        path.write_text("machine_id,name,ip\nm1,web,192.0.2.1\n", encoding="utf-8")
        with self.assertRaises(InventoryError):
            inventory.load_inventory(path, 3.0)


if __name__ == "__main__":
    unittest.main()
