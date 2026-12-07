import tempfile
import unittest
from pathlib import Path
from app.diagnosis import analyze,format_report,RULES
from app.storage import record_session,get_sessions

class DiagnosticsTests(unittest.TestCase):
    def test_guidance(self):
        x=analyze(['P0171'],{'stft':22})[0]
        self.assertFalse(x['confirmed'])
        self.assertTrue(x['checks'])
        self.assertIn('STFT',format_report(x))
    def test_unknown_code_not_guessed(self):
        x=analyze(['U9999'])[0]
        self.assertFalse(x['confirmed'])
        self.assertEqual(x['severity'],'Noma’lum')
    def test_no_duplicate(self):
        self.assertEqual(len(analyze(['P0300','P0300'])),1)
    def test_storage_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'history.sqlite3'
            record_session('Cobalt',2020,'DEMO',['P0171'],'','Test',path)
            rows=get_sessions(path=path)
            self.assertEqual(rows[0][1],'Cobalt')
            self.assertEqual(rows[0][5],'P0171')
    def test_invalid_vin(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                record_session('Cobalt',2020,'DEMO',[],vin='INVALID',path=Path(tmp)/'x.db')
