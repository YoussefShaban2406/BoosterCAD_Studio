"""The retired manual click-to-define-port workflow must not be exposed."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class TestNoManualPortDefinitionStep(unittest.TestCase):
    def test_main_window_has_only_candidate_selection_for_port_roles(self):
        app = (ROOT / "src/boostercad/ui/app.py").read_text(encoding="utf-8")
        self.assertIn('("Import Pump", self.import_pump), ("Identify Ports", self.identify)', app)
        self.assertIn('lay.addRow("Suction port", self.s)', app)
        self.assertIn('lay.addRow("Delivery port", self.d)', app)
        self.assertNotIn("PortEditorDialog", app)
        self.assertNotIn("_set_pick_mode", app)
        self.assertNotIn("MouseMoveEvent", app)

    def test_manual_port_dialog_is_not_in_ui_dialogs(self):
        dialogs = (ROOT / "src/boostercad/ui/dialogs.py").read_text(encoding="utf-8")
        self.assertNotIn("class PortEditorDialog", dialogs)


if __name__ == "__main__":
    unittest.main()
