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

    def test_mode09_vin_decoding_with_item_index(self):
        from app.advanced import decode_vin_payload
        self.assertEqual(decode_vin_payload(bytes([1]) + VIN.encode("ascii")), VIN)
        self.assertEqual(decode_vin_payload(bytes([0,1]) + VIN.encode("ascii")), VIN)
        self.assertIsNone(decode_vin_payload(bytes([1]) + b"BAD"))

    def test_j2534_identity_read_only_response(self):
        from app.j2534 import J2534OBD
        adapter = object.__new__(J2534OBD)
        adapter.query = lambda mode,pid,timeout=2.5: (
            bytes([1])+VIN.encode("ascii") if (mode,pid)==(9,2)
            else b"\\x01EXAMPLE_CAL" if (mode,pid)==(9,4)
            else None
        )
        identity = adapter.identity()
        self.assertEqual(identity["vin"],VIN)
        self.assertEqual(identity["vin_source"],"read_only_obd_mode09_pid02")
        self.assertEqual(identity["vin_status"],"obd_mode09_read_unverified")
        self.assertEqual(identity["calibration_status"],"raw_unverified")

    def test_invalid_ecu_vin_does_not_become_authority(self):
        from app.j2534 import J2534OBD
        adapter = object.__new__(J2534OBD)
        adapter.query = lambda mode,pid,timeout=2.5: b"bad" if pid == 2 else None
        identity = adapter.identity()
        self.assertIsNone(identity["vin"])
        self.assertEqual(identity["vin_status"],"invalid_or_incomplete_response")
