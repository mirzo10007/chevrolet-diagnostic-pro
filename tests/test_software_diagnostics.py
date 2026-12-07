import unittest
from app.software_diagnostics import inspect_software

class SoftwareDiagnosticsTests(unittest.TestCase):
    def test_p0602_does_not_authorize_flash(self):
        x=inspect_software(["P0602"])
        self.assertFalse(x["confirmed_software_defect"])
        self.assertFalse(x["findings"][0]["automatic_programming_allowed"])
        self.assertTrue(x["findings"][0]["checks"])
    def test_u0100_is_not_proof_of_bad_firmware(self):
        x=inspect_software(["U0100"],communication={"status":"no_response"})
        self.assertTrue(any("aloqa" in f["topic"].lower() for f in x["findings"]))
        self.assertTrue(any("adapter" in w.lower() for w in x["warnings"]))
    def test_unknown_code_no_invented_repair(self):
        x=inspect_software(["P9999"])
        self.assertIsNone(x["findings"][0]["dtc"])
    def test_calibration_raw_unverified(self):
        x=inspect_software([],identity={"calibration_status":"raw_unverified","calibration_raw_hex":"abcd"})
        self.assertEqual(x["identity"]["calibration_raw_hex"],"abcd")
        self.assertTrue(any("dekodlanmagan" in w for w in x["warnings"]))
