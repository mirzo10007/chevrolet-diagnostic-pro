import unittest
from app.advanced import (scan_blocks, snapshot, compare_snapshots,
                          summarize_series, decode_vin_payload, system_capabilities)
from app.selftest import check_environment

class AdvancedTests(unittest.TestCase):
    def test_scan_does_not_invent_gm_results(self):
        result=scan_blocks(None, demo=True)
        self.assertEqual(result["TCM"]["status"],"not_tested")
        self.assertEqual(result["ECM (generic OBD-II)"]["status"],"DEMO")
    def test_scan_generic_no_response(self):
        class Fake:
            def query(self,*args,**kwargs): return None
        result=scan_blocks(Fake())
        self.assertEqual(result["ECM (generic OBD-II)"]["status"],"no_response")
        self.assertEqual(result["ABS"]["status"],"unsupported")
    def test_before_after_not_false_confirmation(self):
        a=snapshot("Cobalt",2020,"DEMO",{"rpm":800},["P0171"],phase="before")
        b=snapshot("Cobalt",2020,"DEMO",{"rpm":850},[],phase="after")
        comparison=compare_snapshots(a,b)
        self.assertEqual(comparison["cleared_from_list"],["P0171"])
        self.assertFalse(comparison["verified_repaired"])
        self.assertEqual(comparison["sensor_changes"]["rpm"]["change"],50)
    def test_mismatch_rejected(self):
        a=snapshot("Cobalt",2020,"DEMO")
        b=snapshot("Spark",2020,"DEMO",phase="after")
        with self.assertRaises(ValueError):compare_snapshots(a,b)
    def test_series(self):
        x=summarize_series([{"rpm":800},{"rpm":900}])
        self.assertEqual(x["rpm"]["median"],850)
    def test_vin(self):
        self.assertEqual(decode_vin_payload(b"1G1JC5SH9D4123456"),"1G1JC5SH9D4123456")
        self.assertIsNone(decode_vin_payload(b"bad"))
    def test_capabilities(self):
        self.assertEqual(system_capabilities()["write_actions"],"disabled")
        self.assertIn("process_bits",check_environment())
