"""Theme metadata tests (actual GUI startup is checked in Windows CI)."""
import unittest
from app.ui_theme import PALETTES, NAVIGATION, theme_colors

class DesktopThemeTests(unittest.TestCase):
    def test_modes_complete(self):
        for mode in ("dark","light"):
            palette=theme_colors(mode)
            for key in ("background","panel","card","sidebar","input","text",
                        "muted","accent","accent_text","border","chart"):
                self.assertIn(key,palette)
                self.assertRegex(palette[key],r"^#[0-9A-Fa-f]{6}$")
    def test_navigation_contains_all_pages_once(self):
        self.assertEqual(sorted(i for _,i in NAVIGATION),list(range(8)))
    def test_palettes_distinct(self):
        self.assertNotEqual(PALETTES["dark"]["background"],
                            PALETTES["light"]["background"])
