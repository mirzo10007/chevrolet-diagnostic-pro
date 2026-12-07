import unittest
from app.ui_scroll import ScrollablePage

class ScrollablePageTests(unittest.TestCase):
    def test_widget_exists(self):
        self.assertTrue(callable(ScrollablePage))
