import unittest
from app.software_repair import (
    create_repair_plan, check_oem_handoff, format_repair_plan, valid_vin
)
class SoftwareRepairTests(unittest.TestCase):
    def plan(self,**kwargs):
        return create_repair_plan("Cobalt",2020,"ECM",["P0602"],**kwargs)

    def test_known_code_not_write(self):
        p=self.plan()
        self.assertFalse(p["ecu_write_enabled"])
        self.assertFalse(p["repair_confirmed"])
        self.assertIn("kalibrovka",p["repair_topic"].lower())

    def test_unknown_code_no_fake_fix(self):
        p=create_repair_plan("Spark",2015,"BCM",["P1234"])
        self.assertFalse(p["ecu_write_enabled"])
        self.assertIn("isbotlamaydi",p["recommendation"])

    def test_bad_vin_rejected(self):
        with self.assertRaises(ValueError):
            self.plan(vin="TEST")
        with self.assertRaises(ValueError):
            self.plan(vin="1G1JC5SH9D4IO3456")

    def test_mismatch_blocks(self):
        p=self.plan(vin="1G1JC5SH9D4123456",ecu_part="X",calibration="Y")
        c={x:True for x in ("recorded_baseline","power_supply","vehicle_secure",
                            "authorized_tool","matching_calibration","recovery_procedure")}
        result=check_oem_handoff(p,c,"1G1JC5SH9D4000000","OEM ref")
        self.assertTrue(any("VIN MOS EMAS" in s for s in result["blockers"]))
        self.assertFalse(result["ecu_write_enabled"])

    def test_even_all_checks_dont_authorize_writes(self):
        p=self.plan(vin="1G1JC5SH9D4123456",ecu_part="ECM-01",calibration="CAL-01")
        c={x:True for x in ("recorded_baseline","power_supply","vehicle_secure",
                            "authorized_tool","matching_calibration","recovery_procedure")}
        result=check_oem_handoff(p,c,"1G1JC5SH9D4123456","OEM bulletin 123",
                                 scanned_vin="1G1JC5SH9D4123456")
        self.assertTrue(result["all_operator_checks_documented"])
        self.assertFalse(result["ecu_write_enabled"])
        self.assertFalse(result["repair_confirmed"])

    def test_missing_checks_hold(self):
        p=self.plan()
        r=check_oem_handoff(p,{"authorized_tool":True})
        self.assertFalse(r["all_operator_checks_documented"])
        self.assertTrue(len(r["blockers"])>=5)

    def test_model_and_module_validate(self):
        with self.assertRaises(ValueError):
            create_repair_plan("Unknown",2020,"ECM")
        with self.assertRaises(ValueError):
            create_repair_plan("Cobalt",2020,"DANGEROUS")

    def test_report_legible(self):
        p=self.plan()
        r=format_repair_plan(p)
        self.assertIn("DASTURIY NOSOZLIK",r)
        self.assertIn("ECU",r)
        self.assertIn("yozmang",r)

    def test_vin_rule(self):
        self.assertTrue(valid_vin("1G1JC5SH9D4123456"))
        self.assertFalse(valid_vin("1G1JC5SH9D4IO3456"))

    def test_no_scanned_vin_never_ready(self):
        p=self.plan(vin="1G1JC5SH9D4123456",ecu_part="ECM-01",calibration="CAL-01")
        checks={name:True for name in (
            "recorded_baseline","power_supply","vehicle_secure","authorized_tool",
            "matching_calibration","recovery_procedure"
        )}
        result=check_oem_handoff(p,checks,"1G1JC5SH9D4123456","OEM bulletin 123")
        self.assertFalse(result["all_operator_checks_documented"])
        self.assertTrue(any("obd_mode09" in text.lower() for text in result["blockers"]))
        self.assertFalse(result["ecu_write_enabled"])
