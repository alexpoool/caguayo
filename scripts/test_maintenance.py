import unittest
from unittest.mock import patch
import maintenance as m


class MaintenanceTests(unittest.TestCase):
    def test_reject_system_or_invalid_names(self):
        for name in ("postgres", "template1", "../data", "db;drop"):
            with self.subTest(name=name), self.assertRaises(RuntimeError):
                m.safe_name(name)
        self.assertEqual(m.safe_name("caguayo_sa"), "caguayo_sa")

    def test_etl_reject_other_database(self):
        with patch.object(m.dev, "inspect_database") as inspect:
            with self.assertRaises(RuntimeError):
                m.etl({"CENTRAL_DATABASE": "caguayo_sa"}, None, "maramar", True)
            inspect.assert_not_called()

    def test_maintenance_refuses_running_backend(self):
        with patch.object(m.dev, "port_busy", return_value=True):
            with self.assertRaises(RuntimeError):
                m.ensure_stopped()

    def test_noninteractive_confirmation_rejected(self):
        with patch.object(m.sys.stdin, "isatty", return_value=False):
            with self.assertRaises(RuntimeError):
                m.confirm("Test", "CREAR")


if __name__ == "__main__":
    unittest.main()
