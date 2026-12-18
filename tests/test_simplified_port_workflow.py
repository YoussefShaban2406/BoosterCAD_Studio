from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class TestFourStepPortWorkflow(unittest.TestCase):
    def test_toolbar_exposes_import_identify_and_generate_without_extra_port_definition_steps(self):
        app = (ROOT / "src/boostercad/ui/app.py").read_text(encoding="utf-8")
        self.assertIn('("Import Pump", self.import_pump), ("Identify Ports", self.identify)', app)
        self.assertNotIn('("Define Port (click)"', app)
        self.assertNotIn('("Define Port (type)"', app)

    def test_port_dialog_only_assigns_suction_and_delivery(self):
        app = (ROOT / "src/boostercad/ui/app.py").read_text(encoding="utf-8")
        dialog = app[app.index("class PortDialog"):app.index("class MainWindow")]
        self.assertIn('lay.addRow("Suction port", self.s)', dialog)
        self.assertIn('lay.addRow("Delivery port", self.d)', dialog)
        self.assertNotIn("DN (confirm)", dialog)
        self.assertNotIn("Pump UP direction", dialog)
        self.assertNotIn("connection type", dialog.lower())

    def test_import_does_not_identify_pump_model_or_assign_roles_from_filename(self):
        pipeline = (ROOT / "src/boostercad/assembly/pipeline.py").read_text(encoding="utf-8")
        app = (ROOT / "src/boostercad/ui/app.py").read_text(encoding="utf-8")
        self.assertNotIn("datasheet.find_sheet", pipeline)
        self.assertNotIn("promote_model_drawing_matches", pipeline)
        self.assertNotIn("assign_roles", app)
        self.assertIn("Detected {len(self.imp.ports)} possible interface(s)", app)

    def test_generate_does_not_force_an_extra_options_dialog(self):
        app = (ROOT / "src/boostercad/ui/app.py").read_text(encoding="utf-8")
        generate = app[app.index("    def generate(self, *_):"):app.index("    @guard\n    def regenerate", app.index("    def generate(self, *_):"))]
        self.assertIn("self.regenerate()", generate)
        self.assertNotIn("self.options_()", generate)


if __name__ == "__main__":
    unittest.main()
