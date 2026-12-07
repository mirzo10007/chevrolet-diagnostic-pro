import unittest
from app.j2534 import J2534OBD
from app.core import AdapterError

class ReadOnlyOBDTests(unittest.TestCase):
    def test_block_write_mode(self):
        adapter=object.__new__(J2534OBD)
        for mode in (0x04,0x08,0x10,0x27,0x2E,0x34):
            with self.subTest(mode=mode), self.assertRaises(AdapterError):
                adapter.query(mode)
    def test_reject_pid_outside_allowlist(self):
        adapter=object.__new__(J2534OBD)
        with self.assertRaises(AdapterError):
            adapter.query(1,0xFF)
        with self.assertRaises(AdapterError):
            adapter.query(9,0x99)
    def test_reject_nonzero_freeze_frame(self):
        adapter=object.__new__(J2534OBD)
        with self.assertRaises(AdapterError):
            adapter.query(2,0x05,frame=1)
