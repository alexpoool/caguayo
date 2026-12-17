import unittest

import auditoria_fase1 as audit


class AuditorSafetyTests(unittest.TestCase):
    def test_rrhh_paths_are_excluded(self):
        self.assertTrue(audit.excluded_path("backend/src/rrhh/empleados.py"))
        self.assertTrue(audit.excluded_path("backend/src/nomina/calculo.py"))

    def test_economic_path_is_not_excluded(self):
        self.assertFalse(audit.excluded_path("backend/src/pagos/pago_service.py"))

    def test_secret_redaction(self):
        text = audit.redact("password=abc123 token:xyz987")
        self.assertNotIn("abc123", text)
        self.assertNotIn("xyz987", text)
        self.assertIn("[REDACTADO]", text)

    def test_record_keeps_explicit_status(self):
        rows = []
        audit.record(rows, "T-01", "Prueba", "NO EJECUTADA", "No se ejecutó")
        self.assertEqual(rows[0]["status"], "NO EJECUTADA")
        self.assertEqual(rows[0]["id"], "T-01")

    def test_excluded_directory_token_is_case_insensitive(self):
        self.assertTrue(audit.excluded_path("Backend/RRHH/Empleado.py"))


if __name__ == "__main__":
    unittest.main()
