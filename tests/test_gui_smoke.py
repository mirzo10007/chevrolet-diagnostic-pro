"""Windows Tk GUI smoke tests. Run on the GitHub Windows build runners."""
import sys
import tkinter as tk
import unittest

from app.ui_theme import NAVIGATION, PALETTES


@unittest.skipUnless(sys.platform == "win32", "Windows desktop smoke test")
class WindowsGuiSmokeTests(unittest.TestCase):
    def test_gui_initialization_navigation_and_theme_switch(self):
        from app.gui import GUI
        root = tk.Tk()
        root.withdraw()
        try:
            gui = GUI(root)
            root.update_idletasks()
            self.assertEqual(len(gui.tabs.tabs()), len(NAVIGATION))
            self.assertEqual(len(gui.nav_buttons), len(NAVIGATION))
            self.assertEqual(gui.theme.mode, "dark")
            self.assertEqual(gui.car_summary.get(), "Cobalt  /  2020")
            gui.tabs.select(gui.repair_tab)
            gui.sync_navigation()
            self.assertEqual(gui.tabs.index(gui.tabs.select()), 7)
            self.assertEqual(str(gui.nav_buttons[7].cget("style")), "NavSelected.TButton")
            gui.toggle_theme()
            self.assertEqual(gui.theme.mode, "light")
            self.assertTrue(gui.repair_scroller.canvas.winfo_exists())
            gui.tabs.select(gui.home_tab)
            root.update_idletasks()
        finally:
            root.destroy()

    def test_demo_does_not_impersonate_physical_scanner(self):
        from app.gui import GUI
        root = tk.Tk()
        root.withdraw()
        try:
            gui = GUI(root)
            gui.mode.set("DEMO")
            gui.connect()
            self.assertTrue(gui.active)
            self.assertIn("DEMO", gui.connection_summary.get())
            gui.disconnect()
            self.assertEqual(gui.connection_summary.get(), "Ulanmagan")
        finally:
            root.destroy()
