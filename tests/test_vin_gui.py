import unittest
from app.vin_gui import VinWorkflowMixin

class VinGuiTests(unittest.TestCase):
    def test_mixin_has_safe_callbacks(self):
        self.assertTrue(callable(VinWorkflowMixin.compare_vin_ui))
        self.assertTrue(callable(VinWorkflowMixin.read_vin_to_workflow))
        self.assertTrue(callable(VinWorkflowMixin.make_vin_job_ui))
        self.assertTrue(callable(VinWorkflowMixin.reset_vin_session))

class FakeVar:
    def __init__(self,value=""):self.value=value
    def set(self,value):self.value=value
    def get(self):return self.value

class FakeHost(VinWorkflowMixin):
    def __init__(self):
        self.repair_obd_vin=FakeVar()
        self.repair_oem_vin=FakeVar("1G1JC5SH9D4123456")
        self.repair_target_cal=FakeVar("target")
        self.repair_authorized=FakeVar(True)
        self.last_identity={}
        self.vin_job=None
        self.handoff=None
        self.notices=[]
    def note(self,message):self.notices.append(message)

class VINSessionTests(unittest.TestCase):
    def test_valid_obd_identity_sets_scanned_only(self):
        host=FakeHost()
        host.vin_identity_received({
            "vin":"1G1JC5SH9D4123456",
            "vin_status":"obd_mode09_read_unverified",
            "vin_source":"read_only_obd_mode09_pid02"
        })
        self.assertEqual(host.repair_obd_vin.get(),"1G1JC5SH9D4123456")
        self.assertEqual(host.repair_oem_vin.get(),"1G1JC5SH9D4123456")

    def test_invalid_identity_clears_scanned(self):
        host=FakeHost()
        host.repair_obd_vin.set("1G1JC5SH9D4123456")
        host.vin_identity_received({"vin":None,"vin_status":"invalid_or_incomplete_response"})
        self.assertEqual(host.repair_obd_vin.get(),"")

    def test_new_connection_clears_old_vin_and_permissions(self):
        host=FakeHost()
        host.repair_obd_vin.set("1G1JC5SH9D4123456")
        host.vin_job={"old":"job"}
        host.reset_vin_session()
        self.assertEqual(host.repair_obd_vin.get(),"")
        self.assertEqual(host.repair_oem_vin.get(),"")
        self.assertEqual(host.repair_target_cal.get(),"")
        self.assertFalse(host.repair_authorized.get())
        self.assertIsNone(host.vin_job)
