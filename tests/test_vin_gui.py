import unittest
from app.vin_gui import VinWorkflowMixin

class VinGuiTests(unittest.TestCase):
    def test_mixin_has_safe_callbacks(self):
        self.assertTrue(callable(VinWorkflowMixin.compare_vin_ui))
        self.assertTrue(callable(VinWorkflowMixin.read_vin_to_workflow))
        self.assertTrue(callable(VinWorkflowMixin.make_vin_job_ui))
        self.assertTrue(callable(VinWorkflowMixin.reset_vin_session))
