import tempfile
import unittest
from pathlib import Path
from app.customers import add_visit,list_visits

class CustomerTests(unittest.TestCase):
    def test_history_and_reuse(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"test.sqlite3"
            a=add_visit("Ali","Cobalt",2020,plate="01A123AA",mileage_km=30000,
                        dtcs=["P0171"],path=db)
            b=add_visit("Ali","Cobalt",2020,plate="01A123AA",mileage_km=30010,
                        dtcs=[],phase="after",path=db)
            self.assertTrue(b>a)
            visits=list_visits(path=db)
            self.assertEqual(len(visits),2)
            self.assertEqual(visits[0][2],"Ali")
            self.assertEqual(visits[1][9],"P0171")
    def test_validation(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                add_visit("","Spark",2020,path=Path(d)/"x.db")
            with self.assertRaises(ValueError):
                add_visit("Ali","Spark",2020,mileage_km=-1,path=Path(d)/"x.db")
