"""Dependency-free professional Tk/ttk look for Chevrolet Diagnostic Pro.

Two high-contrast palettes, keyboard accessible navigation, no web assets or
cloud calls.  Uses the built-in 'clam' ttk theme for predictable Windows EXE
rendering and leaves diagnostic transport untouched.
"""
from __future__ import annotations

from tkinter import ttk

PALETTES = {
    "dark": {
        "background": "#0B1422",
        "panel": "#112237",
        "card": "#172B40",
        "sidebar": "#081827",
        "input": "#102033",
        "text": "#F1F6FA",
        "muted": "#9BB1C5",
        "accent": "#16B5AD",
        "accent_active": "#0C948E",
        "accent_text": "#051619",
        "border": "#294158",
        "hover": "#234058",
        "danger": "#D86B6E",
        "warning": "#E7B662",
        "chart": "#101E31",
        "chart_line": "#42D8CE",
    },
    "light": {
        "background": "#F0F4F8",
        "panel": "#FFFFFF",
        "card": "#E9F1F7",
        "sidebar": "#E3EDF4",
        "input": "#FFFFFF",
        "text": "#12283B",
        "muted": "#586C7E",
        "accent": "#067F7B",
        "accent_active": "#056E6B",
        "accent_text": "#FFFFFF",
        "border": "#CAD6E0",
        "hover": "#D1E5EE",
        "danger": "#B94C54",
        "warning": "#936317",
        "chart": "#E7EEF5",
        "chart_line": "#007F78",
    },
}

# The tab ids follow the order used in app.gui.GUI.build.
NAVIGATION = (
    ("Bosh sahifa", 0),
    ("Jonli sensorlar", 1),
    ("Xato kodlari (DTC)", 2),
    ("AutoStart mosligi", 3),
    ("Mijozlar va tarix", 4),
    ("Nosozlik tahlili", 5),
    ("Kengaytirilgan", 6),
    ("VIN / Dasturiy ta'mir", 7),
)


class DesktopTheme:
    def __init__(self, root, mode="dark"):
        self.root = root
        self.style = ttk.Style(root)
        self.mode = mode
        self.text_widgets = []
        self.canvas_widgets = []
        self._configure_base()
        self.apply(mode)

    def _configure_base(self):
        themes = self.style.theme_names()
        if "clam" in themes:
            self.style.theme_use("clam")
        # Keep the ttk Notebook keyboard-accessible while navigating from
        # the sidebar. Tab headers are visually hidden to avoid duplication.
        self.style.layout("Sidebar.TNotebook.Tab", [])

    def apply(self, mode):
        if mode not in PALETTES:
            raise ValueError("Unknown theme: " + str(mode))
        self.mode = mode
        p = PALETTES[mode]
        self.root.configure(background=p["background"])
        s = self.style
        s.configure("TFrame", background=p["background"])
        s.configure("Shell.TFrame", background=p["background"])
        s.configure("Panel.TFrame", background=p["panel"])
        s.configure("Sidebar.TFrame", background=p["sidebar"])
        s.configure("Card.TFrame", background=p["card"], relief="flat")
        s.configure("Header.TFrame", background=p["panel"])
        s.configure("TLabel", background=p["background"], foreground=p["text"],
                    font=("Segoe UI", 10))
        for name, bg, fg, font in (
            ("Brand.TLabel", p["sidebar"], p["text"], ("Segoe UI", 17, "bold")),
            ("SidebarHint.TLabel", p["sidebar"], p["muted"], ("Segoe UI", 9)),
            ("HeaderTitle.TLabel", p["panel"], p["text"], ("Segoe UI", 17, "bold")),
            ("HeaderHint.TLabel", p["panel"], p["muted"], ("Segoe UI", 9)),
            ("PageTitle.TLabel", p["background"], p["text"], ("Segoe UI", 17, "bold")),
            ("Subtle.TLabel", p["background"], p["muted"], ("Segoe UI", 9)),
            ("CardTitle.TLabel", p["card"], p["muted"], ("Segoe UI", 9)),
            ("CardValue.TLabel", p["card"], p["text"], ("Segoe UI", 13, "bold")),
            ("Status.TLabel", p["panel"], p["muted"], ("Segoe UI", 9)),
        ):
            s.configure(name, background=bg, foreground=fg, font=font)
        s.configure("TButton", font=("Segoe UI", 10), padding=(12, 8),
                    foreground=p["text"], background=p["card"], borderwidth=0,
                    relief="flat", focuscolor=p["accent"])
        s.map("TButton",
              background=[("disabled", p["panel"]), ("pressed", p["hover"]),
                          ("active", p["hover"])],
              foreground=[("disabled", p["muted"])])
        s.configure("Primary.TButton", background=p["accent"],
                    foreground=p["accent_text"], font=("Segoe UI", 10, "bold"),
                    padding=(12, 11), borderwidth=0)
        s.map("Primary.TButton",
              background=[("active", p["accent_active"]), ("pressed", p["accent_active"])],
              foreground=[("disabled", p["muted"])])
        s.configure("Nav.TButton", background=p["sidebar"], foreground=p["muted"],
                    padding=(15, 12), anchor="w", borderwidth=0,
                    font=("Segoe UI", 10))
        s.map("Nav.TButton", background=[("active", p["hover"])],
              foreground=[("active", p["text"])])
        s.configure("NavSelected.TButton", background=p["accent"], foreground=p["accent_text"],
                    padding=(15, 12), anchor="w", borderwidth=0,
                    font=("Segoe UI", 10, "bold"))
        s.map("NavSelected.TButton",
              background=[("active", p["accent_active"])])
        s.configure("TEntry", padding=(7, 7), foreground=p["text"],
                    fieldbackground=p["input"], bordercolor=p["border"],
                    insertcolor=p["text"], relief="flat", borderwidth=1)
        s.configure("TCombobox", padding=(7, 7), foreground=p["text"],
                    fieldbackground=p["input"], selectbackground=p["accent"],
                    selectforeground=p["accent_text"], bordercolor=p["border"])
        s.map("TCombobox",
              fieldbackground=[("readonly", p["input"])],
              foreground=[("readonly", p["text"])],
              selectforeground=[("readonly", p["text"])])
        s.configure("TCheckbutton", background=p["background"], foreground=p["text"],
                    font=("Segoe UI", 10))
        s.map("TCheckbutton", background=[("active", p["background"])],
              foreground=[("active", p["text"])])
        s.configure("TScale", background=p["background"])
        s.configure("TScrollbar", background=p["card"],
                    troughcolor=p["background"], arrowcolor=p["text"])
        s.configure("TSeparator", background=p["border"])
        s.configure("TLabelFrame", background=p["background"], bordercolor=p["border"])
        s.configure("TLabelFrame.Label", background=p["background"],
                    foreground=p["text"], font=("Segoe UI", 10, "bold"))
        s.configure("Treeview", background=p["panel"], foreground=p["text"],
                    fieldbackground=p["panel"], borderwidth=0,
                    font=("Segoe UI", 10), rowheight=31)
        s.map("Treeview", background=[("selected", p["accent"])],
              foreground=[("selected", p["accent_text"])])
        s.configure("Treeview.Heading", background=p["card"], foreground=p["text"],
                    font=("Segoe UI", 10, "bold"), padding=(8, 9), relief="flat")
        s.map("Treeview.Heading", background=[("active", p["hover"])])
        s.configure("Sidebar.TNotebook", background=p["background"], borderwidth=0,
                    tabmargins=0)
        s.configure("Sidebar.TNotebook.Tab", background=p["background"],
                    foreground=p["text"], padding=0, borderwidth=0)
        for widget in self.text_widgets:
            try:
                widget.configure(bg=p["panel"], fg=p["text"],
                                 insertbackground=p["text"],
                                 selectbackground=p["accent"],
                                 selectforeground=p["accent_text"],
                                 highlightthickness=1, highlightbackground=p["border"],
                                 relief="flat", bd=0, padx=10, pady=8)
            except Exception:
                pass
        for widget, role in self.canvas_widgets:
            try:
                widget.configure(bg=p["background"] if role == "page" else p["chart"],
                                 highlightthickness=0, bd=0)
            except Exception:
                pass

    def register_text(self, widget):
        self.text_widgets.append(widget)
        self.apply(self.mode)
        return widget

    def register_canvas(self, widget, role="chart"):
        self.canvas_widgets.append((widget, role))
        self.apply(self.mode)
        return widget

    def toggle(self):
        self.apply("light" if self.mode == "dark" else "dark")
        return self.mode


def theme_colors(mode):
    return dict(PALETTES[mode])
