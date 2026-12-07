import unittest
from app.vin_programming import compare_vins,make_vin_programming_job,format_vin_job,valid_vin
VIN = "1G1JC5SH9D4123456"
ALT = "1G1JC5SH9D4123457"

class VINProgrammingTests(unittest.TestCase):
    def test_vin_validity(self):
        self.assertTrue(valid_vin(VIN))
        self.assertFalse(valid_vin("1G1JC5SH9D4IO3456"))
    def test_requires_actual_obd_vin(self):
        x=compare_vins(VIN,"",VIN)
        self.assertFalse(x["match"])
        self.assertFalse(x["programming_authorized"])
    def test_mismatched_vin_blocks(self):
        x=compare_vins(VIN,ALT,VIN)
        self.assertEqual(x["status"],"BLOCKED")
        self.assertTrue(x["blockers"])
    def test_matching_vins_never_grant_ecu_write(self):
        job=make_vin_programming_job(
            "Cobalt",2021,"ECM",VIN,VIN,VIN,ecu_part_number="EXAMPLE",
            current_calibration="A",target_calibration="B",
            oem_procedure="Manual review",authorized_service=True)
        self.assertTrue(job["vin_comparison"]["match"])
        self.assertTrue(job["work_order_ready_for_external_oem_review"])
        self.assertFalse(job["ecu_write_enabled"])
        self.assertEqual(job["actual_ecu_programming"],"NOT_IMPLEMENTED")
    def test_no_auth_blocks(self):
        job=make_vin_programming_job("Cobalt",2021,"ECM",VIN,VIN,VIN)
        self.assertFalse(job["work_order_ready_for_external_oem_review"])
        self.assertFalse(job["ecu_write_enabled"])
    def test_unknown_module_rejected(self):
        with self.assertRaises(ValueError):
            make_vin_programming_job("Cobalt",2021,"IMMOBILIZER",VIN,VIN,VIN)
    def test_written_report_is_clear(self):
        job=make_vin_programming_job("Spark",2015,"ECM",VIN,"",VIN)
        report=format_vin_job(job)
        self.assertIn("YOZMAYDI",report)
        self.assertIn("TO'XTATILGAN",report)
