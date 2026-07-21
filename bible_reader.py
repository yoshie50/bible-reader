#!/usr/bin/env python3
"""
Bible Reader — Modern Apple-style UI with CustomTkinter.
Click any verse for an AI explanation from Azriel.
"""

import json, urllib.request, urllib.error, re, subprocess, threading
import customtkinter as ctk
from pathlib import Path
import pyperclip
from PIL import Image, ImageTk

# ── Books ─────────────────────────────────────────────────────────────────────
OT = ["Genesis","Exodus","Leviticus","Numbers","Deuteronomy","Joshua","Judges",
      "Ruth","1 Samuel","2 Samuel","1 Kings","2 Kings","1 Chronicles","2 Chronicles",
      "Ezra","Nehemiah","Esther","Job","Psalms","Proverbs","Ecclesiastes",
      "Song of Solomon","Isaiah","Jeremiah","Lamentations","Ezekiel","Daniel",
      "Hosea","Joel","Amos","Obadiah","Jonah","Micah","Nahum","Habakkuk",
      "Zephaniah","Haggai","Zechariah","Malachi"]
NT = ["Matthew","Mark","Luke","John","Acts","Romans","1 Corinthians",
      "2 Corinthians","Galatians","Ephesians","Philippians","Colossians",
      "1 Thessalonians","2 Thessalonians","1 Timothy","2 Timothy","Titus",
      "Philemon","Hebrews","James","1 Peter","2 Peter","1 John","2 John",
      "3 John","Jude","Revelation"]
ALL_BOOKS = OT + NT
BOOK_ABBR = {b: b.upper()[:3] for b in ALL_BOOKS}
# Override with real abbreviations
BOOK_ABBR.update({
    "Genesis":"GEN","Exodus":"EXO","Leviticus":"LEV","Numbers":"NUM",
    "Deuteronomy":"DEU","Joshua":"JOS","Judges":"JDG","Ruth":"RUT",
    "1 Samuel":"1SA","2 Samuel":"2SA","1 Kings":"1KI","2 Kings":"2KI",
    "1 Chronicles":"1CH","2 Chronicles":"2CH","Ezra":"EZR","Nehemiah":"NEH",
    "Esther":"EST","Job":"JOB","Psalms":"PSA","Proverbs":"PRO",
    "Ecclesiastes":"ECC","Song of Solomon":"SNG","Isaiah":"ISA","Jeremiah":"JER",
    "Lamentations":"LAM","Ezekiel":"EZK","Daniel":"DAN","Hosea":"HOS",
    "Joel":"JOL","Amos":"AMO","Obadiah":"OBA","Jonah":"JON","Micah":"MIC",
    "Nahum":"NAM","Habakkuk":"HAB","Zephaniah":"ZEP","Haggai":"HAG",
    "Zechariah":"ZEC","Malachi":"MAL",
    "Matthew":"MAT","Mark":"MRK","Luke":"LUK","John":"JHN","Acts":"ACT",
    "Romans":"ROM","1 Corinthians":"1CO","2 Corinthians":"2CO","Galatians":"GAL",
    "Ephesians":"EPH","Philippians":"PHP","Colossians":"COL","1 Thessalonians":"1TH",
    "2 Thessalonians":"2TH","1 Timothy":"1TI","2 Timothy":"2TI","Titus":"TIT",
    "Philemon":"PHM","Hebrews":"HEB","James":"JAS","1 Peter":"1PE",
    "2 Peter":"2PE","1 John":"1JN","2 John":"2JN","3 John":"3JN","Jude":"JUD",
    "Revelation":"REV",
})
MAX_CH = {"Genesis":50,"Exodus":40,"Leviticus":27,"Numbers":36,"Deuteronomy":34,
          "Joshua":24,"Judges":21,"Ruth":4,"1 Samuel":31,"2 Samuel":24,
          "1 Kings":22,"2 Kings":25,"1 Chronicles":29,"2 Chronicles":36,"Ezra":10,
          "Nehemiah":13,"Esther":10,"Job":42,"Psalms":150,"Proverbs":31,
          "Ecclesiastes":12,"Song of Solomon":8,"Isaiah":66,"Jeremiah":52,
          "Lamentations":5,"Ezekiel":48,"Daniel":12,"Hosea":14,"Joel":3,"Amos":9,
          "Obadiah":1,"Jonah":4,"Micah":7,"Nahum":3,"Habakkuk":3,"Zephaniah":3,
          "Haggai":2,"Zechariah":14,"Malachi":4,"Matthew":28,"Mark":16,"Luke":24,
          "John":21,"Acts":28,"Romans":16,"1 Corinthians":16,"2 Corinthians":13,
          "Galatians":6,"Ephesians":6,"Philippians":4,"Colossians":4,
          "1 Thessalonians":5,"2 Thessalonians":3,"1 Timothy":6,"2 Timothy":4,
          "Titus":3,"Philemon":1,"Hebrews":13,"James":5,"1 Peter":5,"2 Peter":3,
          "1 John":5,"2 John":1,"3 John":1,"Jude":1,"Revelation":22}

# ── Design tokens ────────────────────────────────────────────────────────────
# A single source of truth for color / type, so the whole UI stays consistent
# and re-theming (light/dark) never drifts out of sync between widgets.

ACCENT        = "#5D5FEF"   # Indigo — primary brand accent
ACCENT_HOVER  = "#4B4DDB"
ACCENT_DEEP   = "#4340C4"   # header gradient / pressed states
ACCENT_SOFT   = ("#EEEEFE", "#26264A")   # tinted accent background (light, dark)

C = {   # (light, dark) pairs
    "bg":          ("#F4F4F7", "#18181A"),
    "surface":     ("#FFFFFF", "#232326"),
    "surface_alt": ("#FAFAFC", "#1F1F22"),
    "border":      ("#E4E4E9", "#333336"),
    "border_soft": ("#EEEEF2", "#2A2A2D"),
    "text":        ("#1C1C1E", "#F5F5F7"),
    "text_2":      ("#6E6E76", "#AEAEB4"),
    "text_3":      ("#9A9AA1", "#7E7E85"),
    "danger":      ("#D64545", "#F56B6B"),
    "success":     ("#2E9E5B", "#4ADE80"),
}

FONT = "Segoe UI Variable Text"
FONT_DISPLAY = "Segoe UI Variable Display"

F_BRAND    = (f"{FONT_DISPLAY} Semibold", 16)
F_H1       = (f"{FONT_DISPLAY} Light", 25)
F_H2       = (f"{FONT} Semibold", 15)
F_LABEL    = (f"{FONT} Semibold", 9)     # eyebrow / section caption (upper-case)
F_BODY     = (FONT, 13)
F_BODY_SM  = (FONT, 11)
F_SMALL    = (FONT, 10)
F_BTN      = (f"{FONT} Semibold", 12)
F_BADGE    = ("Segoe UI Semibold", 10)

TRANSLATIONS = [
    "BSB — Berean Standard Bible",
    "ENGWEBP — World English Bible",
]
TESTAMENT_OPTIONS = ["All", "Old Testament", "New Testament"]

GENRE_COLORS = {
    "law":        ("#B8860B", "#D9A83A"),
    "history":    ("#1E6FA0", "#5DADE2"),
    "poetry":     ("#7D3C98", "#B98BD1"),
    "major_prop": ("#B03A2E", "#E86B60"),
    "minor_prop": ("#C1600B", "#E8963F"),
    "gospels":    ("#1E8449", "#58D68D"),
    "epistles":   ("#0F8C7C", "#48C9B0"),
    "apocalypse": ("#6C3483", "#A569C9"),
}
GENRE_NAMES = {
    "law": "Law", "history": "History", "poetry": "Wisdom & Poetry",
    "major_prop": "Major Prophets", "minor_prop": "Minor Prophets",
    "gospels": "Gospels", "epistles": "Epistles", "apocalypse": "Revelation",
}


def get_genre(book):
    bn = book.lower()
    if bn in ("genesis","exodus","leviticus","numbers","deuteronomy"): return "law"
    if bn in ("joshua","judges","ruth","1 samuel","2 samuel","1 kings",
              "2 kings","1 chronicles","2 chronicles","ezra","nehemiah","esther"): return "history"
    if bn in ("job","psalms","proverbs","ecclesiastes","song of solomon"): return "poetry"
    if bn in ("isaiah","jeremiah","lamentations","ezekiel","daniel"): return "major_prop"
    if bn in ("hosea","joel","amos","obadiah","jonah","micah","nahum",
              "habakkuk","zephaniah","haggai","zechariah","malachi"): return "minor_prop"
    if bn in ("matthew","mark","luke","john"): return "gospels"
    if bn in ("acts","romans","1 corinthians","2 corinthians","galatians",
              "ephesians","philippians","colossians","1 thessalonians",
              "2 thessalonians","1 timothy","2 timothy","titus","philemon",
              "hebrews","james","1 peter","2 peter","1 john","2 john","3 john","jude"): return "epistles"
    if bn == "revelation": return "apocalypse"
    return "history"


def genre_color(book, dark=False):
    g = get_genre(book)
    c = GENRE_COLORS.get(g, (ACCENT, ACCENT))
    return c[1] if dark else c[0]


def shade(hex_color, factor):
    """Lighten (factor > 1) or darken (factor < 1) a hex color."""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"#{min(255, int(r*factor)):02x}{min(255, int(g*factor)):02x}{min(255, int(b*factor)):02x}"


def tint(hex_color, dark=False):
    """A soft background tint of a genre color, used behind badges/pills."""
    return shade(hex_color, 2.0 if not dark else 0.30)


class BibleReader:
    API = "https://bible.helloao.org/api"
    COMM = "tyndale"

    def __init__(self):
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self.root = ctk.CTk()
        self.root.title("Bible Reader")
        self.root.geometry("1360x820")
        self.root.minsize(1060, 620)
        self.root.configure(fg_color=C["bg"])
        self._set_icon()

        # Move to second monitor if available
        self._move_to_second_monitor()

        # State
        self._ref = ""
        self._verses = {}
        self._verse_widgets = {}
        self._comm_cache = {}
        self._tr_code = "BSB"
        self._loading = False
        self._anim_job = None
        self._anim_frame = 0

        # Layout: 3 cols, 3 rows
        self.root.grid_rowconfigure(0, weight=0)
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_rowconfigure(2, weight=0)
        self.root.grid_columnconfigure(0, weight=0, minsize=232)
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_columnconfigure(2, weight=0, minsize=400)

        self._build_header()
        self._build_sidebar()
        self._build_chapter_panel()
        self._build_explanation_panel()
        self._build_statusbar()
        self._defaults()

    # ── Icon ───────────────────────────────────────────────────────────────────

    def _set_icon(self):
        candidates = [
            Path(__file__).resolve().parent / "bible_icon.ico",
            Path.home() / "bible_icon.ico",
        ]
        for path in candidates:
            try:
                ico = Image.open(path)
                self._icon = ImageTk.PhotoImage(ico)
                self.root.iconphoto(True, self._icon)
                return
            except Exception:
                continue

    def _move_to_second_monitor(self):
        """Position the window centered on the non-primary monitor if available."""
        try:
            self.root.update_idletasks()
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32

            monitors = []

            class RECT(ctypes.Structure):
                _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                            ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

            MONITORENUMPROC = ctypes.WINFUNCTYPE(
                ctypes.c_bool, wintypes.HANDLE, wintypes.HDC,
                ctypes.POINTER(RECT), wintypes.LPARAM)

            def callback(hMonitor, hdc, rect, data):
                monitors.append((rect[0].left, rect[0].top, rect[0].right, rect[0].bottom))
                return True

            enum_proc = MONITORENUMPROC(callback)
            user32.EnumDisplayMonitors(None, None, enum_proc, 0)

            if len(monitors) < 2:
                return

            secondary = next((m for m in monitors if m[0] != 0 or m[1] != 0), None)
            if secondary is None:
                return

            mon_w = secondary[2] - secondary[0]
            mon_h = secondary[3] - secondary[1]
            win_w, win_h = 1360, 820
            x = secondary[0] + (mon_w - win_w) // 2
            y = secondary[1] + (mon_h - win_h) // 2
            self.root.geometry(f"{win_w}x{win_h}+{x}+{y}")
        except Exception:
            pass

    # ── Reusable styled widgets ──────────────────────────────────────────────
    # Small factory helpers so every dropdown / entry shares identical styling
    # instead of repeating a dozen color kwargs at every call site.

    def _dropdown_kwargs(self):
        return dict(
            fg_color=C["surface"], border_color=C["border"],
            button_color=ACCENT, button_hover_color=ACCENT_HOVER,
            dropdown_fg_color=C["surface"], dropdown_text_color=C["text"],
            dropdown_hover_color=ACCENT_SOFT, text_color=C["text"],
            font=F_BODY_SM, dropdown_font=F_BODY_SM,
        )

    def _make_optionmenu(self, parent, variable, values, command=None, width=198):
        return ctk.CTkOptionMenu(
            parent, variable=variable, values=values, width=width, height=32,
            corner_radius=8, fg_color=C["surface"], button_color=ACCENT,
            button_hover_color=ACCENT_HOVER, dropdown_fg_color=C["surface"],
            dropdown_text_color=C["text"], dropdown_hover_color=ACCENT_SOFT,
            text_color=C["text"], font=F_BODY_SM, dropdown_font=F_BODY_SM,
            command=command,
        )

    def _make_combobox(self, parent, variable, values, command=None, width=198):
        return ctk.CTkComboBox(
            parent, variable=variable, values=values, width=width, height=32,
            corner_radius=8, border_width=1, **self._dropdown_kwargs(),
            command=command,
        )

    def _section_label(self, parent, text):
        return ctk.CTkLabel(parent, text=text, font=F_LABEL,
                             text_color=C["text_3"], anchor="w")

    def _divider(self, parent):
        line = ctk.CTkFrame(parent, height=1, fg_color=C["border_soft"])
        return line

    # ── Theme toggle ──────────────────────────────────────────────────────────

    def _toggle_theme(self):
        going_dark = ctk.get_appearance_mode() == "Light"
        mode = "Dark" if going_dark else "Light"
        ctk.set_appearance_mode(mode)
        self.theme_btn.configure(
            text="🌙" if going_dark else "☀️",
            fg_color="#3F41B5" if going_dark else "#7374F1",
            hover_color="#5355CE" if going_dark else "#8283F3",
        )
        self.glyph.configure(fg_color="#3F41B5" if going_dark else "#7374F1")
        if self._ref:
            self._retheme_verses()

    def _retheme_verses(self):
        dark = ctk.get_appearance_mode() == "Dark"
        card_color = C["surface"][1] if dark else C["surface"][0]
        text_color = C["text"][1] if dark else C["text"][0]
        for vn, widget in self._verse_widgets.items():
            if widget and widget.winfo_exists():
                widget.configure(fg_color=card_color, border_width=1,
                                  border_color=C["border_soft"][1 if dark else 0])
                for child in widget.winfo_children():
                    if isinstance(child, ctk.CTkLabel):
                        child.configure(text_color=text_color)

    # ── Header ─────────────────────────────────────────────────────────────────

    def _build_header(self):
        self.header = ctk.CTkFrame(self.root, height=56, corner_radius=0, fg_color=ACCENT)
        self.header.grid(row=0, column=0, columnspan=3, sticky="ew")
        self.header.grid_propagate(False)

        # subtle depth line under the header
        edge = ctk.CTkFrame(self.header, height=1, fg_color=ACCENT_DEEP)
        edge.place(relx=0, rely=1.0, relwidth=1, anchor="sw")

        brand = ctk.CTkFrame(self.header, fg_color="transparent")
        brand.pack(side="left", padx=(22, 0), pady=10)
        self.glyph = ctk.CTkLabel(brand, text="📖", font=("Segoe UI Emoji", 18),
                              fg_color="#7374F1", corner_radius=9,
                              width=34, height=34)
        self.glyph.pack(side="left")
        ctk.CTkLabel(brand, text="Bible Reader", font=F_BRAND,
                     text_color="#FFFFFF").pack(side="left", padx=(10, 0))

        self.theme_btn = ctk.CTkButton(
            self.header, text="☀️", width=36, height=36, corner_radius=18,
            fg_color="#7374F1", hover_color="#8283F3",
            font=("Segoe UI Emoji", 14), command=self._toggle_theme,
        )
        self.theme_btn.pack(side="right", padx=(0, 20), pady=10)

    # ── Sidebar ────────────────────────────────────────────────────────────────

    def _build_sidebar(self):
        self.sidebar = ctk.CTkFrame(self.root, width=232, corner_radius=0,
                                     fg_color=C["bg"])
        self.sidebar.grid(row=1, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        edge = ctk.CTkFrame(self.sidebar, width=1, fg_color=C["border"])
        edge.place(relx=1.0, rely=0, relheight=1, anchor="ne")

        sb_scroll = ctk.CTkScrollableFrame(self.sidebar, fg_color="transparent", corner_radius=0)
        sb_scroll.pack(fill="both", expand=True)

        padx = 16
        sp = {"padx": padx}

        # ── Group card: Reading settings ──
        group = ctk.CTkFrame(sb_scroll, fg_color=C["surface"], corner_radius=12,
                              border_width=1, border_color=C["border_soft"])
        group.pack(fill="x", padx=padx, pady=(18, 12))
        gp = {"padx": 14}

        self._section_label(group, "TRANSLATION").pack(fill="x", **gp, pady=(14, 4))
        self.tr_v = ctk.StringVar(value=TRANSLATIONS[0])
        self._make_optionmenu(group, self.tr_v, TRANSLATIONS, width=170).pack(**gp, pady=(0, 4))

        self._section_label(group, "TESTAMENT").pack(fill="x", **gp, pady=(10, 4))
        self.test_v = ctk.StringVar(value="All")
        self._make_optionmenu(group, self.test_v, TESTAMENT_OPTIONS,
                               command=self._filter_books, width=170).pack(**gp, pady=(0, 4))

        self._section_label(group, "BOOK").pack(fill="x", **gp, pady=(10, 4))
        self.book_filter = ctk.StringVar()
        search_entry = ctk.CTkEntry(
            group, textvariable=self.book_filter, placeholder_text="🔍  Search books…",
            width=170, height=32, corner_radius=8,
            fg_color=C["surface_alt"], border_color=C["border"],
            text_color=C["text"], placeholder_text_color=C["text_3"], font=F_BODY_SM,
        )
        search_entry.pack(**gp, pady=(0, 6))
        search_entry.bind("<KeyRelease>", self._filter_books)

        self.b_v = ctk.StringVar()
        self.b_dd = self._make_combobox(group, self.b_v, ALL_BOOKS,
                                         command=self._rebuild_ch, width=170)
        self.b_dd.pack(**gp, pady=(0, 4))

        self._section_label(group, "CHAPTER").pack(fill="x", **gp, pady=(10, 4))
        self.c_v = ctk.StringVar()
        self.c_dd = self._make_combobox(group, self.c_v, ["1"], width=170)
        self.c_dd.pack(**gp, pady=(0, 14))

        # ── Load button ──
        self.go_btn = ctk.CTkButton(
            sb_scroll, text="Load Chapter", command=self._load,
            fg_color=ACCENT, hover_color=ACCENT_HOVER,
            height=40, corner_radius=10, font=F_BTN,
        )
        self.go_btn.pack(fill="x", padx=padx, pady=(0, 4))

        # ── Tip ──
        tip = ctk.CTkFrame(sb_scroll, fg_color=ACCENT_SOFT, corner_radius=10)
        tip.pack(fill="x", padx=padx, pady=(14, 14))
        ctk.CTkLabel(tip, text="💡  Tap a verse number for\nAzriel's explanation",
                     font=F_SMALL, text_color=C["text_2"], justify="left",
                     anchor="w").pack(fill="x", padx=12, pady=10)

        # ── Recent readings ──
        self._section_label(sb_scroll, "RECENT READINGS").pack(fill="x", **sp, pady=(2, 6))
        self.recent_list = ctk.CTkTextbox(
            sb_scroll, height=110, corner_radius=10,
            fg_color=C["surface"], border_width=1, border_color=C["border_soft"],
            text_color=C["text_2"], font=F_SMALL, activate_scrollbars=False,
        )
        self.recent_list.pack(fill="x", padx=padx, pady=(0, 16))
        self.recent_list.insert("1.0", "No readings yet\n")
        self.recent_list.configure(state="disabled")

    def _filter_books(self, *args):
        q = self.book_filter.get().lower().strip()
        testament = self.test_v.get()

        if testament == "Old Testament":
            books = OT
        elif testament == "New Testament":
            books = NT
        else:
            books = ALL_BOOKS

        if q:
            books = [b for b in books if q in b.lower()]

        self.b_dd.configure(values=books)
        if books:
            self.b_v.set(books[0])
            self._rebuild_ch()

    # ── Chapter panel ──────────────────────────────────────────────────────────

    def _build_chapter_panel(self):
        self.ch_scroll = ctk.CTkScrollableFrame(self.root, corner_radius=0, fg_color=C["bg"])
        self.ch_scroll.grid(row=1, column=1, sticky="nsew")

        self.v_container = ctk.CTkFrame(self.ch_scroll, fg_color="transparent")
        self.v_container.pack(fill="both", expand=True, padx=28, pady=(20, 6))

        title_row = ctk.CTkFrame(self.v_container, fg_color="transparent")
        title_row.pack(fill="x")

        self.ch_title = ctk.CTkLabel(title_row, text="Select a chapter",
                                      font=F_H1, text_color=C["text"], anchor="w")
        self.ch_title.pack(side="left")

        self.genre_tag = ctk.CTkLabel(
            title_row, text="", font=F_SMALL, text_color="#FFFFFF",
            fg_color=ACCENT, corner_radius=10, width=1, height=22,
        )
        self.genre_tag.pack(side="left", padx=(12, 0), pady=(6, 0))

        self.ch_subtitle = ctk.CTkLabel(self.v_container, text="", font=F_BODY_SM,
                                         text_color=C["text_2"], anchor="w")
        self.ch_subtitle.pack(fill="x", pady=(2, 12))

        self.verses_frame = ctk.CTkFrame(self.v_container, fg_color="transparent")
        self.verses_frame.pack(fill="both", expand=True)
        self.verses_frame.grid_columnconfigure(0, weight=1)

        self.loading_label = None

    def _show_loading(self, msg="Loading"):
        self.go_btn.configure(state="disabled")
        for w in self.verses_frame.winfo_children():
            w.destroy()
        self.genre_tag.pack_forget()
        self.loading_label = ctk.CTkLabel(self.verses_frame, text=msg,
                                           font=F_BODY, text_color=C["text_2"])
        self.loading_label.grid(pady=70)
        self._animate_status(msg)

    def _clear_loading(self):
        self._stop_animation()
        if self.loading_label:
            self.loading_label.destroy()
            self.loading_label = None

    # ── Small “breathing dots” animation for loading / thinking states ────────

    def _animate_status(self, base_text):
        self._stop_animation()
        self._anim_frame = 0

        def tick():
            dots = "." * (self._anim_frame % 4)
            self.st_v.set(f"{base_text}{dots}")
            self._anim_frame += 1
            self._anim_job = self.root.after(400, tick)

        tick()

    def _stop_animation(self):
        if self._anim_job:
            self.root.after_cancel(self._anim_job)
            self._anim_job = None

    # ── Explanation panel ──────────────────────────────────────────────────────

    def _build_explanation_panel(self):
        self.exp_outer = ctk.CTkFrame(self.root, width=400, corner_radius=0, fg_color=C["bg"])
        self.exp_outer.grid(row=1, column=2, sticky="nsew")
        self.exp_outer.grid_propagate(False)

        edge = ctk.CTkFrame(self.exp_outer, width=1, fg_color=C["border"])
        edge.place(relx=0, rely=0, relheight=1, anchor="nw")

        self.exp_scroll = ctk.CTkScrollableFrame(self.exp_outer, corner_radius=0, fg_color="transparent")
        self.exp_scroll.pack(fill="both", expand=True, padx=(1, 0))
        self.exp_scroll.grid_columnconfigure(0, weight=1)
        self.exp_scroll.grid_rowconfigure(3, weight=1)

        # Accent strip (recolors to match the current verse's genre)
        self.exp_accent = ctk.CTkFrame(self.exp_scroll, height=3, fg_color=ACCENT, corner_radius=0)
        self.exp_accent.grid(row=0, column=0, sticky="ew")

        header_frame = ctk.CTkFrame(self.exp_scroll, fg_color="transparent")
        header_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=(18, 4))
        header_frame.grid_columnconfigure(0, weight=1)

        self.exp_title = ctk.CTkLabel(header_frame, text="Explanation", font=F_H2,
                                       text_color=C["text"], anchor="w")
        self.exp_title.grid(row=0, column=0, sticky="w")

        self.copy_btn = ctk.CTkButton(
            header_frame, text="📋", width=32, height=30, corner_radius=15,
            fg_color=C["surface_alt"], hover_color=ACCENT_SOFT,
            text_color=C["text_2"], font=F_BODY_SM, command=self._copy_explanation,
        )
        self.copy_btn.grid(row=0, column=1, padx=(4, 0))
        self.copy_btn.configure(state="disabled")

        sep = self._divider(self.exp_scroll)
        sep.grid(row=2, column=0, sticky="ew", padx=20)

        self.exp_text = ctk.CTkTextbox(
            self.exp_scroll, font=F_BODY, wrap="word", fg_color="transparent",
            text_color=C["text"], activate_scrollbars=False,
        )
        self.exp_text.grid(row=3, column=0, sticky="nsew", padx=20, pady=(14, 20))
        self._show_hint()

    # ── Status bar ─────────────────────────────────────────────────────────────

    def _build_statusbar(self):
        self.st_bar = ctk.CTkFrame(self.root, height=32, corner_radius=0, fg_color=C["surface"])
        self.st_bar.grid(row=2, column=0, columnspan=3, sticky="ew")
        self.st_bar.grid_propagate(False)

        edge = ctk.CTkFrame(self.st_bar, height=1, fg_color=C["border"])
        edge.place(relx=0, rely=0, relwidth=1, anchor="nw")

        self.st_v = ctk.StringVar(value="Ready")
        ctk.CTkLabel(self.st_bar, textvariable=self.st_v, font=F_SMALL,
                     text_color=C["text_2"]).pack(side="left", padx=16, pady=6)

    # ── Defaults ───────────────────────────────────────────────────────────────

    def _defaults(self):
        self._rebuild_ch()
        self.b_v.set("Ecclesiastes")
        self._rebuild_ch()
        self.c_v.set("10")
        self._load()

    def _rebuild_ch(self, *args):
        b = self.b_v.get()
        if not b:
            self.c_dd.configure(values=[])
            self.c_v.set("")
            return
        chs = [str(i) for i in range(1, MAX_CH.get(b, 50) + 1)]
        self.c_dd.configure(values=chs)
        self.c_v.set("1")

    # ── Load chapter ────────────────────────────────────────────────────────────

    def _load(self):
        book = self.b_v.get().strip()
        ch = self.c_v.get().strip()
        if not book or not ch:
            return

        self._show_loading(f"Loading {book} {ch}")
        self.root.update()

        td = self.tr_v.get()
        tc = td.split(" — ")[0] if " — " in td else "BSB"
        self._tr_code = tc
        abbr = BOOK_ABBR.get(book, "")
        if not abbr:
            self._show_err("Unknown book")
            return

        self._ref = f"{book} {ch}"
        self._verses = {}
        self._verse_widgets = {}

        url = f"{self.API}/{tc}/{abbr}/{ch}.json"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "BR/7"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode())
            self._clear_loading()
            self._display(data, book, ch, td, abbr)
            ck = f"{abbr}/{ch}"
            if ck not in self._comm_cache:
                self._fetch_comm(ck)
        except urllib.error.HTTPError as e:
            self._clear_loading()
            self._show_err(f"HTTP {e.code}: {e.reason}")
        except Exception as e:
            self._clear_loading()
            self._show_err(str(e))

    def _display(self, data, book, ch, td, abbr):
        for w in self.verses_frame.winfo_children():
            w.destroy()
        self._verse_widgets = {}

        ref = f"{book} {ch}"
        dark = ctk.get_appearance_mode() == "Dark"
        card_color = C["surface"][1] if dark else C["surface"][0]
        text_color = C["text"][1] if dark else C["text"][0]
        border_color = C["border_soft"][1] if dark else C["border_soft"][0]

        gc = genre_color(book, dark)
        gc_tint = tint(gc, dark)

        def hover_of(c):
            return shade(c, 0.82 if not dark else 1.18)

        # Title + genre tag + accent color updates
        self.ch_title.configure(text=ref)
        genre = get_genre(book)
        self.genre_tag.configure(text=f"  {GENRE_NAMES.get(genre, '')}  ", fg_color=gc)
        self.genre_tag.pack(side="left", padx=(12, 0), pady=(6, 0))
        self.exp_accent.configure(fg_color=gc)

        chapter = data.get("chapter", {}).get("content", [])
        vc = 0

        for item in chapter:
            t = item.get("type", "")
            raw = item.get("content", "")

            if t == "heading":
                txt = "".join(raw) if isinstance(raw, list) else str(raw)
                hdr_row = ctk.CTkFrame(self.verses_frame, fg_color="transparent")
                hdr_row.pack(fill="x", padx=4, pady=(14, 4))
                dot = ctk.CTkFrame(hdr_row, width=3, height=15, fg_color=gc, corner_radius=2)
                dot.pack(side="left", padx=(0, 8))
                ctk.CTkLabel(hdr_row, text=txt.upper(), font=F_H2, text_color=gc,
                             anchor="w", justify="left").pack(side="left", fill="x", expand=True)

            elif t == "verse":
                vn = item.get("number", "")
                parts = []
                for p in (raw if isinstance(raw, list) else [raw]):
                    parts.append(p.get("text", "") if isinstance(p, dict) else str(p))
                vt = "".join(parts)
                if not vt.strip():
                    continue

                self._verses[vn] = vt

                v_card = ctk.CTkFrame(self.verses_frame, fg_color=card_color,
                                       corner_radius=12, border_width=1,
                                       border_color=border_color)
                v_card.pack(fill="x", pady=3)
                v_card.grid_columnconfigure(1, weight=1)

                # Subtle hover highlight on the whole card — always checks current theme
                def on_enter(e, card=v_card):
                    d = ctk.get_appearance_mode() == "Dark"
                    card.configure(fg_color=C["surface"][1] if d else C["surface"][0])
                    card.configure(fg_color=shade(card.cget("fg_color"),
                                                  0.985 if not d else 1.08))

                def on_leave(e, card=v_card):
                    d = ctk.get_appearance_mode() == "Dark"
                    card.configure(fg_color=C["surface"][1] if d else C["surface"][0])

                v_card.bind("<Enter>", on_enter)
                v_card.bind("<Leave>", on_leave)

                # Verse badge — soft tinted pill, fills solid on hover
                v_badge = ctk.CTkButton(
                    v_card, text=str(vn), width=34, height=30, corner_radius=15,
                    fg_color=gc_tint, hover_color=gc, text_color=gc,
                    font=F_BADGE, command=lambda v=vn: self._explain(v),
                )
                v_badge.grid(row=0, column=0, sticky="nw", padx=(12, 10), pady=10)

                v_text = ctk.CTkLabel(v_card, text=vt, font=F_BODY, text_color=text_color,
                                       anchor="w", justify="left", wraplength=600)
                v_text.grid(row=0, column=1, sticky="ew", padx=(0, 16), pady=10)

                self._verse_widgets[vn] = v_card
                vc += 1

        tr_name = td.split(" — ")[0]
        self.st_v.set(f"📖  {ref}   ·   {vc} verses   ·   {tr_name}   ·   {GENRE_NAMES.get(genre, '')}")
        self.go_btn.configure(state="normal")

        self._show_hint()
        self._add_recent(ref)

    def _add_recent(self, ref):
        self.recent_list.configure(state="normal")
        current = self.recent_list.get("1.0", "end-1c").strip()
        lines = [l for l in current.split("\n") if l.strip() and l.strip() != "No readings yet"]
        if ref not in lines:
            lines.insert(0, ref)
            lines = lines[:8]
        self.recent_list.delete("1.0", "end")
        self.recent_list.insert("1.0", "\n".join(lines))
        self.recent_list.configure(state="disabled")

    # ── Show hint ──────────────────────────────────────────────────────────────

    def _show_hint(self):
        self.exp_title.configure(text="Explanation")
        self.exp_text.configure(state="normal")
        self.exp_text.delete("1.0", "end")
        self.exp_text.tag_config("center", justify="center")
        self.exp_text.insert(
            "1.0",
            "✨\n\nTap a verse number to have\nAzriel explain it in plain,\nmodern language.",
            "center",
        )
        self.exp_text.configure(state="disabled")
        self.copy_btn.configure(state="disabled")

    # ── Error ──────────────────────────────────────────────────────────────────

    def _show_err(self, msg):
        for w in self.verses_frame.winfo_children():
            w.destroy()
        self.genre_tag.pack_forget()
        err_card = ctk.CTkFrame(self.verses_frame, fg_color=C["surface"], corner_radius=12,
                                 border_width=1, border_color=C["border_soft"])
        err_card.grid(pady=40, sticky="ew")
        ctk.CTkLabel(err_card, text=f"⚠️  {msg}", font=F_BODY,
                     text_color=C["danger"]).pack(padx=24, pady=20)
        self.ch_title.configure(text="Something went wrong")
        self.ch_subtitle.configure(text=msg)
        self.st_v.set(f"❌  {msg}")
        self.go_btn.configure(state="normal")

    # ── Fetch commentary ───────────────────────────────────────────────────────

    def _fetch_comm(self, ck):
        url = f"{self.API}/c/{self.COMM}/{ck}.json"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "BR/7"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode())
            entries = [c for c in data.get("chapter", {}).get("content", [])
                       if c.get("type") == "verse"]
            vm = {}
            ch_n = ck.split("/")[1]
            for e in entries:
                text = "".join(e.get("content", []))
                m = re.search(rf'{re.escape(ch_n)}:(\d+)(?:-(\d+))?', text)
                if m:
                    sv = int(m.group(1))
                    ev = int(m.group(2)) if m.group(2) else int(m.group(1))
                    clean = re.sub(r'^\d+:\d+(?:-\d+)?\s*', '', text).strip()
                    for vn in range(sv, ev + 1):
                        vm[vn] = clean
            self._comm_cache[ck] = vm
        except Exception:
            self._comm_cache[ck] = {}

    # ── Explain verse ──────────────────────────────────────────────────────────

    def _explain(self, vn):
        if self._loading:
            return
        self._loading = True
        vn = int(vn)
        ref, text = self._ref, self._verses.get(vn, "")

        self.exp_title.configure(text=f"{ref}, v{vn}")
        self.exp_text.configure(state="normal")
        self.exp_text.delete("1.0", "end")
        self.exp_text.insert("1.0", "Asking Azriel")
        self.exp_text.configure(state="disabled")
        self.copy_btn.configure(state="disabled")
        self._animate_status(f"🔍  Consulting Azriel on {ref}, v{vn}")

        if text:
            try:
                pyperclip.copy(f"{ref}, v{vn}\n\n{text}")
            except Exception:
                pass

        q = f'Explain {ref}, verse {vn} in 2-4 plain sentences. Just the explanation.'
        threading.Thread(target=self._ask, args=(q, ref, vn, text), daemon=True).start()

    def _ask(self, query, ref, vn, text):
        exp = ""
        sid = None
        try:
            r = subprocess.run(
                ["hermes", "-p", "bible-scholar", "chat", "-q", query, "--quiet"],
                capture_output=True, text=True, timeout=25)
            out = r.stdout.strip()
            lines = out.split("\n")
            if lines and lines[0].startswith("session_id:"):
                sid = lines[0].split(":", 1)[1].strip()
                lines = lines[1:]
            exp = "\n".join(lines).strip()
            if sid:
                subprocess.run(["hermes", "sessions", "delete", sid, "--yes"],
                                capture_output=True, timeout=10)
        except subprocess.TimeoutExpired:
            exp = ""
        except Exception:
            exp = ""
        self.root.after(0, self._show_resp, ref, vn, text, exp)
        self._loading = False

    def _show_resp(self, ref, vn, text, exp):
        self._stop_animation()
        self.exp_title.configure(text=f"{ref}, v{vn}")
        self.exp_text.configure(state="normal")
        self.exp_text.delete("1.0", "end")

        if exp:
            self.exp_text.insert("1.0", exp)
            self.st_v.set(f"✅  Azriel explained {ref}, v{vn}")
        else:
            ck = None
            parts = ref.split(" ")
            if len(parts) >= 2:
                b = " ".join(parts[:-1])
                c = parts[-1]
                a = BOOK_ABBR.get(b, "")
                if a:
                    ck = f"{a}/{c}"
            tyn = self._comm_cache.get(ck, {}).get(vn, "") if ck else ""
            if tyn:
                self.exp_text.insert("1.0", tyn + "\n\n— Tyndale Open Bible Commentary")
                self.st_v.set(f"📋  Tyndale note on {ref}, v{vn}")
            elif text:
                self.exp_text.insert("1.0", text + "\n\n(Verse text only — no explanation available)")
                self.st_v.set(f"📋  {ref}, v{vn}")
            else:
                self.exp_text.insert("1.0", "No explanation available.")
                self.st_v.set(f"❓  No data for {ref}, v{vn}")

        self.exp_text.configure(state="disabled")
        self.copy_btn.configure(state="normal", text="📋")

    def _copy_explanation(self):
        content = self.exp_text.get("1.0", "end-1c").strip()
        if content:
            try:
                pyperclip.copy(content)
                self.st_v.set("✓  Explanation copied to clipboard")
                self.copy_btn.configure(text="✅")
                self.root.after(1500, lambda: self.copy_btn.configure(text="📋"))
            except Exception:
                pass

    # ── Run ────────────────────────────────────────────────────────────────────

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    BibleReader().run()
