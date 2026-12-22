import unittest

import ejecutar_bloque1 as audit


class Bloque1HelpersTests(unittest.TestCase):
    def test_excludes_rrhh_paths_case_insensitively(self):
        self.assertTrue(audit.is_excluded("backend/src/RRHH/empleados.py"))
        self.assertTrue(audit.is_excluded("backend/src/nomina/calculo.py"))

    def test_keeps_economic_paths(self):
        self.assertFalse(audit.is_excluded("backend/src/pagos/pago_service.py"))

    def test_redacts_url_userinfo(self):
        value = audit.redact("https://user:password@example.test/repo.git")
        self.assertNotIn("user:password", value)
        self.assertIn("[REDACTADO]", value)

    def test_redacts_named_secrets(self):
        value = audit.redact("token=abc123 password:xyz789")
        self.assertNotIn("abc123", value)
        self.assertNotIn("xyz789", value)

    def test_excluded_pathspecs_are_case_insensitive(self):
        values = audit.excluded_pathspecs()
        self.assertTrue(any("rrhh" in item for item in values))
        self.assertTrue(all("icase" in item for item in values))


if __name__ == "__main__":
    unittest.main()
