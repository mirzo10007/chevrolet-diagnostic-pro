"""Catch Windows app import and syntax regressions during CI before EXE packaging."""
import unittest
import importlib

class SmokeImports(unittest.TestCase):
    def test_gui_module(self):
        mod=importlib.import_module('app.gui')
        self.assertTrue(callable(mod.main))
    def test_diagnostic_modules(self):
        from app import j2534, diagnosis, storage
        self.assertTrue(callable(j2534.registered_drivers))
        self.assertTrue(callable(diagnosis.analyze))
        self.assertTrue(callable(storage.record_session))
