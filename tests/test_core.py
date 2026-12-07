import unittest
from app.core import decode_pid, decode_dtcs, Simulator, PIDS
from app.j2534 import _msg

class CoreTests(unittest.TestCase):
    def test_rpm(self): self.assertEqual(decode_pid(0x0C,[0x1A,0xF8]),1726)
    def test_coolant(self): self.assertEqual(decode_pid(0x05,[130]),90)
    def test_battery(self): self.assertEqual(decode_pid(0x42,[0x36,0xB0]),14)
    def test_dtc(self): self.assertEqual(decode_dtcs([3,0,1,0x71]),['P0300','P0171'])
    def test_message_layout(self):
        x = _msg(0x7E0,b'\x01\x0c')
        self.assertEqual(bytes(x.Data[:6]),b'\x00\x00\x07\xe0\x01\x0c')
        self.assertEqual(x.DataSize,6)
    def test_demo(self):
        s=Simulator(); self.assertIn('rpm',s.read())
        s.set_fault('P0171'); self.assertEqual(s.dtcs(),['P0171'])
    def test_supported_pids(self):
        self.assertTrue(all(isinstance(v[0],int) for v in PIDS.values()))

if __name__=='__main__': unittest.main()
