import unittest
from app.technician import next_step,connection_help,format_workflow,guidance_text

class TechnicianTests(unittest.TestCase):
    def test_steps(self):
        self.assertEqual(next_step(),0)
        self.assertEqual(next_step(connected=True),1)
        self.assertEqual(next_step(connected=True,codes_read=True),3)
        self.assertEqual(next_step(connected=True,codes_read=True,before=True),4)
        self.assertEqual(next_step(connected=True,codes_read=True,before=True,after=True),5)
    def test_guidance(self):
        self.assertIn("o'lchov",guidance_text(["P0300"]))
        self.assertIn("javob yo'q",guidance_text([]))
    def test_demonstration_label(self):
        self.assertIn("DEMO",format_workflow(demo=True))
        self.assertIn("tasdiqlanmagan",format_workflow())
    def test_connection_help(self):
        self.assertIn("32/64",connection_help("DLL error"))
        self.assertIn("akkumulyator",connection_help("no_response"))
