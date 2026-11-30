"""Pruebas unitarias del launcher; no requieren BD ni servicios activos."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("dev_launcher", Path(__file__).with_name("dev.py"))
dev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dev)


class DevTests(unittest.TestCase):
    def test_pid_reused_is_not_owned(self):
        with patch.object(dev, "proc_identity", return_value={
            "pid": 123, "group": 123, "start": "new", "state": "S",
        }):
            self.assertFalse(dev.owned({"pid": 123, "group": 123, "start": "old"}))
            self.assertTrue(dev.owned({"pid": 123, "group": 123, "start": "new"}))

    def test_port_conflict_never_kills_other_process(self):
        with patch.object(dev, "require"), patch.object(dev, "config", return_value=({}, None)), \
             patch.object(dev, "read_state", return_value={}), \
             patch.object(dev, "port_busy", return_value=True), \
             patch.object(dev, "launch") as launch, patch.object(dev, "stop") as stop:
            with patch.object(dev, "FRONTEND") as frontend:
                (frontend / "node_modules").is_dir.return_value = True
                with self.assertRaisesRegex(RuntimeError, "Puerto"):
                    dev.start()
            launch.assert_not_called()
            stop.assert_not_called()

    def test_stop_does_not_signal_stale_pid(self):
        with patch.object(dev, "read_state", return_value={"backend": {"pid": 123}}), \
             patch.object(dev, "owned", return_value=False), \
             patch.object(dev, "write_state") as save, patch.object(dev.os, "killpg") as kill:
            self.assertTrue(dev.stop())
            kill.assert_not_called()
            save.assert_called_once_with({})

    def test_parser_migrate_is_explicit(self):
        args = dev.parser().parse_args(["migrate", "caguayo"])
        self.assertEqual(args.database, "caguayo")
        self.assertFalse(args.yes)


if __name__ == "__main__":
    unittest.main()
