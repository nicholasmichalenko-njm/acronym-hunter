"""Stationkeeper's design system for the Qt edition (2.60.0): one set of colors, type, spacing and controls for every
screen, in light and dark (following Windows), so each area that moves to Qt looks finished and alike.

Tokens
- Color: a navy-and-slate neutral with a signal-blue accent (the look of a flight-operations console, not a web app),
  and fixed meaning colors used the same way everywhere: requirement green, context blue, customer's violet, heading
  slate; ok green, warning amber, critical red. Text on every surface meets WCAG 2.1 AA contrast (checked in tests).
- Type: Segoe UI for the interface, Segoe UI Semibold for titles, Cascadia Mono (else Consolas) for IDs and references.
- Spacing: 4, 8, 12, 16, 24, 32. Radius: 6 for controls, 10 for cards, 12 for chips and pills.
Components: Card, Pill, Chip, SectionTitle, EmptyState, Toast, Tile, StackBar (2.62.0), and button kinds (primary, secondary, ghost, danger,
plus decision buttons) set with the "kind" property. Rules only (No AI); nothing leaves the PC.
"""
from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPalette
from PySide6.QtWidgets import (QFrame, QGraphicsOpacityEffect, QHBoxLayout, QLabel, QPushButton, QToolButton,
                               QVBoxLayout, QWidget)

SPACE = {"xs": 4, "s": 8, "m": 12, "l": 16, "xl": 24, "xxl": 32}
RADIUS = {"control": 6, "card": 10, "chip": 12}
UI_FONT, MONO_FONT = "Segoe UI", "Cascadia Mono"
# points; 3.15.0: page 20, card 12, body 10. 4.240.0 (LF1): the page title 22 bold (about 30 px), section 12 semibold
# (16 px), body 10, caption 9 muted; at most three sizes in a view besides the page title.
TYPE = {"display": 22, "title": 12, "body": 10, "small": 9, "label": 8}
FONTS = ("Segoe UI Variable Text", "Segoe UI")        # 4.240.0: Windows 11's variable Segoe where the PC has it


def pick_font(have):
    """4.240.0: the first of FONTS this PC has (have: its font families), else Segoe UI."""
    have = set(have or ())
    return next((f for f in FONTS if f in have), FONTS[-1])

# 4.240.0 (LF1, his card 2026-12-18 20:09 MT "B. Blue and signal"): pages and cards on a neutral ground (near-white in
# light, charcoal in dark); the menu stays navy in both; blue (accent) marks where you are; orange (go) marks what to do
# next: the main button, the menu's "waiting on you" dot (rail_go) and a small next-step mark (go_mark, call b: darker in
# light so it reaches 3:1). Nothing else is orange. Direction page: claude/stationkeeper-look-and-feel-direction.md.
LIGHT = {
    "bg": "#F3F4F6", "surface": "#FFFFFF", "surface2": "#F6F7F9", "border": "#DDE0E5", "border_strong": "#B4BAC3", "box": "#7A828E",   # box: an empty check box's edge (4.309.0)
    "text": "#14171C", "muted": "#5B6470", "faint": "#666F7B",
    "accent": "#1F5FAD", "accent_hover": "#184E90", "accent_fg": "#FFFFFF", "accent_soft": "#E2ECF8",
    "go": "#F08C00", "go_hover": "#F59F26", "go_fg": "#1A1103", "go_mark": "#B86A00",
    "rail": "#0F1E33", "rail_text": "#C7D3E3", "rail_active": "#1F5FAD", "rail_active_text": "#FFFFFF",
    "rail_group": "#9FB1C9", "rail_rule": "#22344F", "rail_sel_bg": "#1C3A63", "rail_sel_bar": "#5B9BEB", "rail_card": "#13253F",
    "rail_done": "#187A40", "rail_done_text": "#FFFFFF", "rail_now_text": "#06101F", "rail_ring": "#3A4B66", "rail_dim": "#8796AB",
    "rail_ok": "#4ADE80", "rail_warn": "#FBBF24",        # 4.27.3: a step's state on the navy, the same in light and dark
    "rail_go": "#F08C00",                                # 4.240.0: waiting on you (orange on the navy, 6.7:1)
    "ok": "#146C36", "ok_soft": "#DCF3E4", "warn": "#9A4508", "warn_soft": "#FCEFD9", "crit": "#B91C1C", "crit_soft": "#FBE2E2",
    "req": "#146C36", "req_soft": "#DCF3E4", "ctx": "#1D4ED8", "ctx_soft": "#DFE8FB", "cust": "#7E22CE", "cust_soft": "#EFE1FA", "cui": "#502B85", "cui_soft": "#EDE6F6",
    "head": "#334155", "head_soft": "#E8EAEE", "focus": "#2E7BE0", "page": "#E4E6EA",
    "border_soft": "#E5E7EB", "accent_line": "#9DB6D9", "accent_tint": "#F2F7FD",
}
DARK = {
    "bg": "#14171C", "surface": "#1C2027", "surface2": "#232832", "border": "#2A303A", "border_strong": "#3D4450", "box": "#7C8593",
    "text": "#ECEEF1", "muted": "#A0A7B1", "faint": "#8C939D",
    "accent": "#5B9BEB", "accent_hover": "#76ADF0", "accent_fg": "#06101F", "accent_soft": "#1E2A3A",
    "go": "#F08C00", "go_hover": "#F59F26", "go_fg": "#1A1103", "go_mark": "#F08C00",
    "ok": "#4ADE80", "ok_soft": "#123323", "warn": "#FBBF24", "warn_soft": "#3A2A0B", "crit": "#F87171", "crit_soft": "#3B1414",
    "req": "#4ADE80", "req_soft": "#133524", "ctx": "#7FA8F5", "ctx_soft": "#172A4D", "cust": "#C59AF5", "cust_soft": "#2C1A44", "cui": "#C4B0EC", "cui_soft": "#2A1D42",
    "head": "#B9BFC8", "head_soft": "#262A31", "focus": "#76ADF0", "page": "#202329",
    "border_soft": "#262B33", "accent_line": "#2E4F7C", "accent_tint": "#18212E",
}
DARK.update({k: v for k, v in LIGHT.items() if k.startswith("rail")})   # 4.27.3: the menu is one navy, light and dark
# what each decision is called and how it is tagged in the page margin (colors come from the tokens)
DECISIONS = {"Keep": ("req", "Compliance requirement", "REQ"), "Context": ("ctx", "Supporting context", "SUPPORTS"),
             "Customer": ("cust", "The customer's (identified, not answered)", "CUSTOMER'S"),
             "Drop": ("head", "Ignored (not in the response)", "IGNORED"),
             "Heading": ("head", "RFP heading", ""), "": ("faint", "Not decided yet", "")}
# box colors on the white page: the same meaning colors, chosen to read on paper in both themes
PAGE_DEC = {"Keep": "#16A34A", "Context": "#2563EB", "Customer": "#7E22CE", "Drop": "#64748B", "Heading": "#334155",
            "": "#94A3B8"}
# 3.18.1: every choice in Review has its own color on the page. A requirement takes its designation's color (L, M, SOW);
# a sentence something was captured from (or a note, question or task made on it) gets the capture color outline.
PAGE_LM = {"L": "#16A34A", "M": "#EA580C", "C": "#0D9488", "SOW": "#0D9488", "I": "#4338CA"}
CAPTURE_COLOR = "#DB2777"
LEGEND = (("Requirement", "#0D9488"), ("Instruction", "#16A34A"), ("Rule", "#B45309"), ("Date", "#1E6B3A"),
          ("Evaluation", "#EA580C"), ("Information", "#7E22CE"), ("Support", "#2563EB"), ("Not designated", "#4D7C0F"),
          ("Ignored", "#64748B"), ("Captured", CAPTURE_COLOR))           # 4.1.0: the shred's piece types


PAGE_PIECE = {"rule": "#B45309", "date": "#1E6B3A"}        # 4.1.0: a Rule or a Date (the customer's) in its own color


def page_color(dec, lm=""):
    """3.18.1: the page color of a decision (a requirement by its designation: L, M or SOW; 4.1.0: a Rule or a Date)."""
    if lm in PAGE_PIECE:
        return PAGE_PIECE[lm]
    if dec == "Keep":
        return PAGE_LM.get(lm or "", "#4D7C0F")
    return PAGE_DEC.get(dec, PAGE_DEC[""])

_current = {"t": LIGHT, "dark": False}


def tokens():
    return _current["t"]


# 4.27.3: a widget's own style is written again when light or dark changes. themed(w, fn): fn(t) gives the sheet from the
# tokens; _RESTYLE holds the components (Pill, Tile, Chip) that write their own in retheme().
import weakref as _weakref
_THEMED = _weakref.WeakKeyDictionary()
_RESTYLE = _weakref.WeakSet()


def themed(w, fn):
    """Set w's style from fn(tokens) now and again on every change of light or dark. fn must not hold w."""
    _THEMED[w] = fn
    w.setStyleSheet(fn(tokens()))
    return w


def retheme():
    """Every registered style written again from the tokens in use. Returns how many."""
    n = 0
    for w, fn in list(_THEMED.items()):
        try:
            w.setStyleSheet(fn(tokens())); n += 1
        except RuntimeError:                         # the widget is gone
            pass
    for w in list(_RESTYLE):
        try:
            w.retheme(); n += 1
        except RuntimeError:
            pass
    return n


def links_again(app):
    """4.378.0 (D80): a label's links keep the color they were written in, so after light or dark changed they are written again."""
    for w in app.allWidgets():
        if isinstance(w, QLabel) and "<a " in w.text() and w.textFormat() != Qt.PlainText:
            text = w.text()
            w.setText(""); w.setText(text)


def is_dark():
    return _current["dark"]


def color(name):
    return QColor(tokens()[name])


def decision(dec):
    """(token name, label, margin tag) of a decision."""
    return DECISIONS.get(dec, DECISIONS[""])


# ------------------------------------------------------------------ contrast (WCAG 2.1)
def _lum(hexcolor):
    h = hexcolor.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# ------------------------------------------------------------------ the style
def qss(t):
    r = RADIUS
    return f"""
* {{ font-family: "{UI_FONT}"; font-size: {TYPE['body']}pt; }}
QWidget {{ color: {t['text']}; }}
QMainWindow, QDialog, QWidget#page {{ background: {t['bg']}; }}
QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: none; }}
QCalendarWidget QWidget#qt_calendar_navigationbar {{ background: {t['surface2']}; }}
QCalendarWidget QToolButton {{ background: transparent; border: none; color: {t['text']}; font-weight: 600; padding: 4px 8px; }}
QCalendarWidget QToolButton:hover {{ color: {t['accent']}; }}
QToolTip {{ background: {t['surface']}; color: {t['text']}; border: 1px solid {t['border']}; padding: 4px 6px; }}
QLabel[role="display"] {{ font-size: {TYPE['display']}pt; font-weight: 700; }}
QLabel[role="title"] {{ font-size: {TYPE['title']}pt; font-weight: 600; }}
QLabel[role="label"] {{ font-size: {TYPE['label']}pt; font-weight: 600; color: {t['muted']}; letter-spacing: 0.6px; }}
QLabel[role="muted"] {{ color: {t['muted']}; }}
QLabel[role="crit"] {{ color: {t['crit']}; font-weight: 600; }}
QLabel[role="mono"] {{ font-family: "{MONO_FONT}", Consolas, monospace; font-size: {TYPE['small']}pt; color: {t['muted']}; }}
QLabel[role="reading"] {{ font-family: Georgia, "Times New Roman", serif; font-size: 12pt; }}
QFrame[card="true"] {{ background: {t['surface']}; border: 1px solid {t['border']}; border-radius: {r['card']}px; }}
QFrame[card="true"] QLabel {{ background: transparent; }}
QFrame#cardhead {{ background: transparent; border: none; border-bottom: 1px solid {t['border_soft']}; }}
QFrame[card="true"][key="true"] {{ border: 1px solid {t['accent_line']}; }}
QFrame#changecard[done="true"] {{ background: {t['surface2']}; }}
QFrame#changecard[sel="true"] {{ border: 2px solid {t['accent']}; }}
QFrame[card="true"][key="true"] QFrame#cardhead {{ background: {t['accent_tint']}; border-top-left-radius: {r['card']}px;
    border-top-right-radius: {r['card']}px; border-bottom: 1px solid {t['accent_line']}; }}
QLabel[role="crumb"] {{ font-size: {TYPE['label']}pt; font-weight: 700; color: {t['muted']}; letter-spacing: 1px; }}
QFrame[bar="true"] {{ background: {t['surface']}; border-bottom: 1px solid {t['border']}; }}
QPushButton {{ background: {t['surface']}; color: {t['text']}; border: 1px solid {t['border_strong']}; border-radius: {r['control']}px;
              padding: 5px 12px; min-height: 18px; }}
QPushButton:hover {{ border-color: {t['accent']}; background: {t['surface2']}; }}
QPushButton:pressed {{ padding: 6px 12px 4px 12px; background: {t['border_soft']}; }}
QPushButton:focus {{ border: 2px solid {t['focus']}; }}
QPushButton:disabled {{ color: {t['faint']}; border-color: {t['border']}; }}
QPushButton[kind="primary"] {{ background: {t['go']}; color: {t['go_fg']}; border: 1px solid {t['go']}; font-weight: 600; }}
QPushButton[kind="primary"]:hover {{ background: {t['go_hover']}; border-color: {t['go_hover']}; }}
QPushButton[kind="primary"]:pressed {{ background: {t['go']}; }}
QPushButton[kind="primary"]:focus {{ border: 2px solid {t['text']}; }}
QPushButton[kind="primary"]:disabled {{ background: {t['surface2']}; color: {t['faint']}; border: 1px solid {t['border']}; }}
QPushButton[kind="ghost"] {{ background: transparent; border: 1px solid transparent; color: {t['accent']}; }}
QPushButton[kind="ghost"]:hover {{ background: {t['accent_soft']}; }}
QPushButton[kind="danger"] {{ color: {t['crit']}; border-color: {t['crit']}; }}
QPushButton[kind="req"] {{ background: {t['req_soft']}; color: {t['req']}; border: 1px solid {t['req']}; font-weight: 600; }}
QPushButton[kind="ctx"] {{ background: {t['ctx_soft']}; color: {t['ctx']}; border: 1px solid {t['ctx']}; font-weight: 600; }}
QPushButton[kind="cust"] {{ background: {t['cust_soft']}; color: {t['cust']}; border: 1px solid {t['cust']}; font-weight: 600; }}
QPushButton[kind="lmM"] {{ background: rgba(234, 88, 12, 0.13); color: #C2410C; border: 1px solid #EA580C; font-weight: 600; }}
QPushButton[kind="lmS"] {{ background: rgba(13, 148, 136, 0.13); color: #0F766E; border: 1px solid #0D9488; font-weight: 600; }}
QPushButton[kind="drop"] {{ background: rgba(100, 116, 139, 0.16); color: {t['text']}; border: 1px solid #64748B; font-weight: 600; }}
QPushButton[kind="cap"] {{ background: transparent; color: {t['text']}; border: 1px solid #DB2777; }}
QPushButton[kind="cap"]:hover {{ background: rgba(219, 39, 119, 0.10); }}
QPushButton#rail {{ background: transparent; color: {t['rail_text']}; border: none; border-radius: {r['control']}px; text-align: left;
                    padding: 7px 12px 7px 20px; font-weight: 400; }}
QPushButton#rail:hover {{ background: rgba(255,255,255,0.06); color: {t['rail_active_text']}; }}
QPushButton#rail:checked {{ background: {t['rail_sel_bg']}; color: {t['rail_active_text']}; font-weight: 600; }}
QPushButton#rail:disabled {{ color: #5E6E84; }}
QPushButton[sk_switch="true"]:checked {{ background: {t['accent']}; color: {t['accent_fg']}; border: 1px solid {t['accent']}; font-weight: 600; }}
QPushButton#rail[offrole="true"] {{ color: #66768C; }}
QPushButton#railgroup {{ background: transparent; color: {t['rail_group']}; border: none; border-top: 1px solid {t['rail_rule']};
    text-align: left; font-size: {TYPE['label']}pt; font-weight: 700; padding: 14px 12px 6px 12px; margin-top: 8px; }}
QPushButton#railgroup[first="true"] {{ border-top: none; margin-top: 4px; }}
QPushButton#railgroup:hover {{ color: {t['rail_active_text']}; }}
QLabel#railcount {{ background: transparent; font-size: {TYPE['label']}pt; font-weight: 600; }}
QLabel#railbeta {{ background: transparent; color: #F2B65A; border: 1px solid #F2B65A; border-radius: 3px; padding: 0 3px;
                  font-size: {TYPE['label'] - 1}pt; font-weight: 700; letter-spacing: 0.5px; }}
QLabel#stdwas {{ color: {t['warn']}; font-size: {TYPE['small']}pt; }}
QLabel#stdchanges {{ background: {t['surface']}; border: 1px solid {t['border_soft']}; border-radius: 6px; padding: 6px 8px; }}
QFrame#pagetabsbox, QFrame#navband {{ background: {t['accent_soft']}; border: none; border-bottom: 1px solid {t['accent_line']}; }}
QTabBar#pagetabs::tab, QTabBar#groupbar::tab {{ background: {t['surface']}; color: {t['accent']}; border: 1px solid {t['accent_line']};
                        border-radius: 13px; padding: 4px 16px; margin: 6px 6px 6px 0; font-weight: 600; }}
QTabBar#pagetabs[closer="true"]::tab {{ padding: 4px 6px; margin: 6px 2px 6px 0; }}
QTabBar#pagetabs::tab:selected, QTabBar#groupbar::tab:selected {{ background: {t['accent']}; color: {t['accent_fg']};
                        border: 1px solid {t['accent']}; }}
QTabBar#pagetabs::tab:hover:!selected, QTabBar#groupbar::tab:hover:!selected {{ border: 1px solid {t['accent']}; color: {t['text']}; }}
QTabBar#sectionbar::tab {{ background: transparent; color: {t['text']}; border: none; border-bottom: 3px solid transparent;
                        padding: 5px 14px 4px 14px; margin-right: 2px; font-weight: 600; }}
QTabBar#sectionbar::tab:selected {{ color: {t['accent']}; border-bottom: 3px solid {t['accent']}; background: {t['surface']}; }}
QTabBar#sectionbar::tab:hover:!selected {{ color: {t['accent']}; }}
QFrame#railEffort {{ background: {t['rail_card']}; border: 1px solid {t['rail_rule']}; border-radius: 8px; margin: 8px 0 2px 0; }}
QFrame#railEffort:hover {{ border-color: {t['rail_sel_bar']}; }}
QFrame#railEffort[here="true"] {{ background: {t['rail_sel_bg']}; border-color: {t['rail_sel_bar']}; }}
QLabel#railEffortCap {{ background: transparent; color: {t['rail_group']}; font-size: {TYPE['label']}pt; font-weight: 600; }}
QLabel#railEffortName {{ background: transparent; color: {t['rail_active_text']}; font-size: {TYPE['body'] + 1}pt; font-weight: 600; }}
QWidget#railbox {{ background: {t['rail']}; }}
QLabel#railhead {{ color: #8FA1BA; font-size: {TYPE['small']}pt; font-weight: 600; letter-spacing: 0.3px; padding: 12px 12px 2px 12px; }}
QLabel#brand {{ color: #FFFFFF; font-size: {TYPE['title']}pt; font-weight: 600; padding: 14px 12px 8px 12px; }}
QLineEdit, QPlainTextEdit, QComboBox {{ background: {t['surface']}; color: {t['text']}; border: 1px solid {t['border_strong']};
                                       border-radius: {r['control']}px; padding: 4px 8px; selection-background-color: {t['accent']}; }}
QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus {{ border: 2px solid {t['focus']}; }}
QComboBox::drop-down {{ border: none; background: transparent; }}
QComboBox QAbstractItemView {{ background: {t['surface']}; color: {t['text']}; selection-background-color: {t['accent_soft']};
                              selection-color: {t['text']}; border: 1px solid {t['border']}; }}
QTreeWidget, QTreeView, QTableView, QListWidget {{ background: {t['surface']}; alternate-background-color: {t['surface2']};
       border: 1px solid {t['border']}; border-radius: {r['card']}px; selection-background-color: {t['accent_soft']};
       selection-color: {t['text']}; }}
QTreeView::item:hover:!selected, QTableView::item:hover:!selected, QListView::item:hover:!selected {{ background: {t['accent_tint']}; }}
QListWidget#sectionList {{ border: none; border-right: 1px solid {t['border']}; border-radius: 0; padding: 12px 8px; }}
QListWidget#sectionList::item {{ padding: 8px 12px 8px 9px; border-left: 3px solid transparent; }}
QListWidget#sectionList::item:selected {{ background: {t['accent_soft']}; color: {t['text']}; border-left: 3px solid {t['accent']}; }}
QHeaderView::section {{ background: {t['surface2']}; color: {t['muted']}; border: none; border-bottom: 1px solid {t['border']};
                        padding: 6px 4px; font-weight: 600; font-size: {TYPE['small']}pt; }}
QSplitter::handle {{ background: {t['border']}; }}
QSplitter::handle:horizontal {{ width: 1px; }}
QSplitter::handle:vertical {{ height: 1px; }}
QStatusBar {{ background: {t['surface']}; color: {t['muted']}; border-top: 1px solid {t['border']}; }}
QCheckBox, QRadioButton {{ spacing: 8px; }}
QScrollBar:vertical {{ background: transparent; width: 11px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {t['border_strong']}; border-radius: 4px; min-height: 30px; }}
QScrollBar:horizontal {{ background: transparent; height: 11px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {t['border_strong']}; border-radius: 4px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QLabel#toast {{ background: {t['text']}; color: {t['surface']}; border-radius: 8px; padding: 9px 14px; font-weight: 600; }}
QFrame#noteBox {{ background: {t['surface']}; border: 2px solid {t['border_strong']}; border-radius: 8px; }}
"""


APPEARANCE = (("windows", "Follow Windows"), ("light", "Light"), ("dark", "Dark"))     # 3.91.0: Settings > Appearance


def head_like(table, cols, align):
    """The headings of cols set as their cells are (4.292.0): use it wherever a table's cells are right or center."""
    for c in cols:
        it = table.horizontalHeaderItem(c)
        if it is not None:
            it.setTextAlignment(align)
    return table


def apply(app, choice=None):
    """Light or dark: the person's choice (Settings > Appearance, 3.91.0), else Windows; the palette and the style for
    the whole app. SK_THEME (tests, support) wins over both. Returns True for dark."""
    # 4.353.3 (D58): a change of colors with every page built stopped the window for 20 seconds and more. Putting one style
    # sheet in place of another makes Qt work each widget out again once for every widget it sits in; taking the old one off
    # first makes it once each, about a quarter of the time. The style itself never changes, so it is set once.
    if app.styleSheet():
        app.setStyleSheet("")
    if getattr(app, "_sk_style", None) is None:
        from .motion import style as _style     # 4.241.0 (LF2): Fusion, with tooltips that wait half a second
        app._sk_style = _style()
        app.setStyle(app._sk_style)
    import os
    want = os.environ.get("SK_THEME", "").lower() or str(choice or "").lower()    # light or dark by choice; else Windows decides
    dark = False
    try:
        dark = app.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except Exception:
        dark = False
    if want in ("light", "dark"):
        dark = want == "dark"
    t = DARK if dark else LIGHT
    try:                                             # 4.29.1: Slate and teal, or the person's own three colors
        from . import palette as _P
        from .modes import settings as _settings
        got = _P.colors_of(_settings() or {})
        t = _P.tokens(t, got, dark) if got else t
    except Exception:                                # noqa: BLE001  a bad saved color never stops the app opening
        t = DARK if dark else LIGHT
    _current.update(t=t, dark=dark)
    pal = QPalette()
    for role, key in ((QPalette.Window, "bg"), (QPalette.WindowText, "text"), (QPalette.Base, "surface"),
                      (QPalette.AlternateBase, "surface2"), (QPalette.Text, "text"), (QPalette.Button, "surface"),
                      (QPalette.ButtonText, "text"), (QPalette.Highlight, "accent"), (QPalette.HighlightedText, "accent_fg"),
                      (QPalette.ToolTipBase, "surface"), (QPalette.ToolTipText, "text"), (QPalette.Link, "accent"),
                      (QPalette.PlaceholderText, "faint"), (QPalette.Mid, "border")):
        pal.setColor(role, QColor(t[key]))
    app.setPalette(pal)
    global UI_FONT
    try:                                             # 4.240.0: Segoe UI Variable where Windows 11 has it
        from PySide6.QtGui import QFontDatabase
        UI_FONT = pick_font(QFontDatabase.families())
    except Exception:                                # noqa: BLE001
        UI_FONT = FONTS[-1]
    f = QFont(UI_FONT, TYPE["body"])
    app.setFont(f)
    retheme()                                        # 4.27.3: every widget's own style follows (with the app's off: quicker)
    app.setStyleSheet(qss(t))
    links_again(app)
    if not getattr(app, "_sk_tuner", None):         # 2.86.0: compact tables, resizable columns, scrolling left and right
        from .adaptive import install
        install(app)
    from .titlecase import install_sizes          # 4.290.0: buttons, tabs and titles measured in title case, as drawn
    install_sizes()
    if not hasattr(app, "_sk_nowheel"):                     # 2.85.0: the wheel scrolls; it never changes a choice
        from .nowheel import install as _nowheel
        _nowheel(app)
    return dark


# ------------------------------------------------------------------ components
_DOTS = {}


def dot_icon(color, size=10):
    """3.15.0: a filled dot in a meaning color, for list and tree rows: the color marks the kind, the text stays plain."""
    from PySide6.QtGui import QIcon, QPixmap
    key = (QColor(color).name(), size)
    if key not in _DOTS:
        pm = QPixmap(size, size); pm.fill(Qt.transparent)
        p = QPainter(pm); p.setRenderHint(QPainter.Antialiasing); p.setPen(Qt.NoPen); p.setBrush(QColor(color))
        p.drawEllipse(1, 1, size - 2, size - 2); p.end()
        _DOTS[key] = QIcon(pm)
    return _DOTS[key]


def label(text, role=None, wrap=True):
    l = QLabel(text)
    if role:
        l.setProperty("role", role)
    l.setWordWrap(wrap)
    return l


class Tall(QLabel):
    """Words that wrap where the form around them keeps a row to one line: it asks for the height they need (4.378.0, D112: a
    long Saved In path lost its second line)."""

    def __init__(self):
        super().__init__(); self.setWordWrap(True)

    def _ask(self):
        self.setMinimumHeight(0)                             # heightForWidth never answers less than the least height
        self.setMinimumHeight(self.heightForWidth(self.width()))

    def setText(self, t):
        super().setText(t); self._ask()

    def resizeEvent(self, e):
        super().resizeEvent(e); self._ask()


def _made_here(b, fn=None):
    from .pointat import made_here, wired
    return wired(made_here(b, 1), fn)


def _no_tick(fn):
    """4.353.1 (D53): a press hands what it runs the button's tick (False). Where the first thing fn takes is optional (a path,
    a name, a loop's k=k), False was taken as the answer; such a fn is run with nothing. One that must have the tick gets it."""
    code, bound = getattr(fn, "__code__", None), getattr(fn, "__self__", None) is not None
    takes = code.co_argcount - bound if code else 0
    return (lambda: fn()) if takes and len(fn.__defaults__ or ()) >= takes else fn


def button(text, kind=None, on_click=None, tip=""):
    b = QPushButton(text)
    if kind:
        b.setProperty("kind", kind)
    if on_click:
        b.clicked.connect(_no_tick(on_click))
    if tip:
        b.setToolTip(tip)
    if text.startswith("+ "):                  # 4.241.0 (LF2): the plus turns a quarter on hover
        from .motion import plus_turn
        plus_turn(b)
    return _made_here(b, on_click)    # 4.104.0: the file and line it was made on, for a note that points at it; 4.105.0: its action


class Card(QFrame):
    """A surface with a title (and an optional subtitle and actions on the right); add content to .body.
    3.15.0: the title sits in its own header row with a rule beneath, so the card's name reads apart from its content;
    key=True marks the one card that matters most on a page (a tinted header and a blue edge)."""

    def __init__(self, title="", subtitle="", actions=(), key=False, say=False):
        """4.242.0 (LF3, his card L2 "Titles speak, tooltips explain"): the subtitle is the title's tooltip, not a line on
        the card; say=True keeps it on the card, for a line that says what a choice will change."""
        super().__init__()
        self.setProperty("card", True)
        if key:
            self.setProperty("key", True)
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        self.head = None
        if title or actions:
            self.head = QFrame(); self.head.setObjectName("cardhead")
            hv = QVBoxLayout(self.head); hv.setSpacing(2)
            hv.setContentsMargins(SPACE["l"], SPACE["m"] - 2, SPACE["l"], SPACE["s"])
            h = QHBoxLayout(); h.setSpacing(SPACE["s"]); hv.addLayout(h)
            if title:
                self.title = label(title, "title", wrap=False); h.addWidget(self.title, 0, Qt.AlignTop)
            h.addStretch(1)
            if actions:                               # 3.20.3: the buttons wrap under each other, so a card fits half width,
                from .adaptive import FlowLayout      # and the subtitle takes the card's full width under them
                self.acts = QWidget(); fl = FlowLayout(self.acts, SPACE["s"])
                for a in actions:
                    fl.addWidget(a)
                h.addWidget(self.acts, 0, Qt.AlignTop)
            if subtitle:
                tip = self.title if (title and not say) else None
                self.subtitle = _Sub(subtitle, tip); hv.addWidget(self.subtitle)
            v.addWidget(self.head)
        self.body = QVBoxLayout()
        self.body.setSpacing(SPACE["s"])
        self.body.setContentsMargins(SPACE["l"], SPACE["m"] if self.head is not None else SPACE["m"], SPACE["l"], SPACE["l"])
        v.addLayout(self.body)

    def add(self, w):
        self.body.addWidget(w)
        return w


class _Sub(QLabel):
    """4.242.0 (LF3): a card's line. With tip (the card's title) it is never shown: its words are the title's tooltip,
    now and whenever they change."""

    def __init__(self, text, tip=None):
        super().__init__()
        self.setProperty("role", "muted")
        self.setWordWrap(True)
        self.tip = tip
        if tip is not None:
            self.setVisible(False)
        self.setText(text)

    def setText(self, text):
        super().setText(text)
        if self.tip is not None:
            self.tip.setToolTip(text)

    def setVisible(self, on):
        super().setVisible(on and self.tip is None)


SHORT_LINE = 90          # 4.242.0 (LF3): the most an empty state's line holds; the rest is the heading's tooltip


def short_line(body):
    """(the line shown, the tooltip): the first sentence of body (or its first clause, before a colon) when it fits
    SHORT_LINE, else nothing shown."""
    body = (body or "").strip()
    if len(body) <= SHORT_LINE:
        return body, ""
    import re
    first = re.split(r"(?<=[.!?])\s+", body, maxsplit=1)[0]
    if len(first) > SHORT_LINE:                      # a long sentence: its first clause, when that says it alone
        first = re.split(r"[:;]\s", first, maxsplit=1)[0].rstrip(".") + "."
    return (first if len(first) <= SHORT_LINE else ""), body


class Pill(QLabel):
    """A short state in its meaning color: tone is a token pair (req, ctx, cust, head, ok, warn, crit, accent).
    3.15.0: a pill is as tall as its text (never stretched into a button shape); dot=True leads it with a dot in its
    color, for a status ("Saved", "No matrix")."""

    def __init__(self, text, tone="accent", dot=False):
        super().__init__()
        from PySide6.QtWidgets import QSizePolicy
        self.dot = dot
        self.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        self.set_tone(tone)
        self.setText(text)
        _RESTYLE.add(self)

    def retheme(self):
        self.set_tone(self._tone)

    def setText(self, text):
        self._plain = text or ""
        if self.dot and text:
            fg = tokens().get(getattr(self, "_tone", "accent"), tokens()["accent"])
            super().setText(f"<span style='color:{fg};font-size:7pt'>\u25cf</span> {_esc(text)}")
        else:
            super().setText(text)

    def text(self):
        return self._plain if self.dot else super().text()

    def set_tone(self, tone):
        t = tokens()
        self._tone = tone
        fg = t.get(tone, t["accent"])
        bg = t.get(tone + "_soft", t["accent_soft"])
        self.setStyleSheet(f"background:{bg};color:{fg};border-radius:{RADIUS['chip']}px;padding:2px 10px;"
                           f"font-weight:600;font-size:{TYPE['small']}pt;")
        if self.dot and getattr(self, "_plain", ""):
            self.setText(self._plain)


def _esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Chip(QFrame):
    """A removable item (a section a requirement is in, a requirement a support sentence backs up)."""

    def __init__(self, text, tone="req", on_remove=None, on_jump=None, remove_tip="Take it out"):
        super().__init__()
        self.setObjectName("chip")
        themed(self, lambda t: f"QFrame#chip{{background:{t.get(tone + '_soft', t['accent_soft'])};border-radius:{RADIUS['chip']}px;"
               f"border:1px solid {t.get(tone, t['accent'])};}} QLabel{{background:transparent;color:{t['text']};}}"
               f"QToolButton{{border:none;background:transparent;color:{t['muted']};font-weight:600;padding:0 4px;}}"
               f"QToolButton:hover{{color:{t['crit']};}}")
        h = QHBoxLayout(self)
        h.setContentsMargins(SPACE["m"], 2, SPACE["xs"], 2)
        self.label = QLabel(text)
        h.addWidget(self.label, 1)
        self.jump = self.remove = None
        if on_jump:
            self.jump = QToolButton(text="Jump"); self.jump.clicked.connect(on_jump); h.addWidget(self.jump)
        if on_remove:
            self.remove = QToolButton(text="×"); self.remove.setToolTip(remove_tip)
            self.remove.clicked.connect(on_remove); h.addWidget(self.remove)


class SectionTitle(QLabel):
    def __init__(self, text):
        super().__init__(text.upper())
        self.setProperty("role", "label")


class EmptyState(QFrame):
    """What goes here, and the one action that fills it."""

    def __init__(self, title, body, action_text="", on_action=None, also=(), width=440):
        """also: (text, function, tooltip) of a second, plain way in, under the orange one (4.309.0). width: the line's, less
        in a side panel."""
        super().__init__()
        v = QVBoxLayout(self)
        v.setAlignment(Qt.AlignCenter)
        v.setSpacing(SPACE["s"])
        t = self.title = label(title, "title", wrap=False); t.setAlignment(Qt.AlignCenter); v.addWidget(t)
        line, tip = short_line(body)                # 4.242.0 (LF3): one heading, at most one short line, one button
        if tip:
            t.setToolTip(tip)
        self.body_text = body
        b = self.line = label(line, "muted"); b.setAlignment(Qt.AlignCenter); b.setFixedWidth(width)
        b.setMinimumHeight(b.heightForWidth(width) + 4)               # a wrapped line is never cut off
        v.addWidget(b, 0, Qt.AlignCenter)
        if not line:
            b.hide()                                # never setVisible(True) before it has a parent: that is a window
        if action_text and on_action:
            v.addWidget(button(action_text, "primary", on_action), 0, Qt.AlignCenter)
        if also:
            v.addWidget(button(also[0], None, *also[1:]), 0, Qt.AlignCenter)


class Toast(QLabel):
    """A short confirmation over the bottom of a window that fades away ("Saved", "3 sentences: not used")."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("toast")
        self.hide()
        # 4.379.0 (E35): the effect is on only while the note fades. Drawing through it draws the window again, and beside a file
        # being read that held the window for 4 to 7 s: then the note goes without fading
        self.eff = QGraphicsOpacityEffect(self); self.eff.setEnabled(False)
        self.setGraphicsEffect(self.eff)
        self.anim = QPropertyAnimation(self.eff, b"opacity", self)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.finished.connect(self._gone)
        self.timer = QTimer(self, singleShot=True, timeout=self._fade)
        self._on_link, self.said = None, ""
        self.linkActivated.connect(self._linked)

    def show_text(self, text, ms=0, link="", on_link=None):
        """4.176.0 (DC1): link, when given, is shown after the text as a link that calls on_link (Open Changes).
        4.357.0 (I2): with no ms a longer notice stays longer, up to the 9 seconds the status bar gives a message."""
        ms = ms or min(9000, max(2600, 60 * len(text)))
        self._on_link, self.said = on_link if link else None, text
        if link:
            import html
            self.setTextFormat(Qt.RichText)
            ink = tokens()["surface"]                     # taken out first: Python 3.11 (the build PC) cannot reuse a quote inside an f-string
            self.setText(html.escape(text) + f' &nbsp;<a href="#go" style="color: {ink};">' + html.escape(link) + "</a>")
        else:
            self.setTextFormat(Qt.AutoText)
            self.setText(text)
        self.adjustSize()
        p = self.parentWidget()
        self.move(max(12, (p.width() - self.width()) // 2), p.height() - self.height() - 46)
        self.anim.stop()
        self.eff.setOpacity(1.0); self.eff.setEnabled(False)
        self.show()
        self.raise_()
        self.timer.start(ms)

    def _linked(self, _href):
        fn, self._on_link = self._on_link, None
        self.timer.stop(); self.hide()
        if fn is not None:
            fn()

    def _gone(self):
        self.hide(); self.eff.setEnabled(False)

    def _fade(self):
        from skqt import closing
        if closing.reads_now():
            return self._gone()
        self.eff.setEnabled(True)
        self.anim.setDuration(350)
        self.anim.setStartValue(1.0)
        self.anim.setEndValue(0.0)
        self.anim.start()


class Tile(QFrame):
    """2.62.0: one number that matters, with what it counts, in its meaning color; clickable when it leads somewhere."""

    def __init__(self, value="", caption="", tone="accent", on_click=None, tip=""):
        super().__init__()
        self.setObjectName("tile")
        self.on_click = on_click
        v = QVBoxLayout(self)
        v.setContentsMargins(SPACE["l"], SPACE["m"], SPACE["l"], SPACE["m"])
        v.setSpacing(2)
        self.value = QLabel(str(value)); self.caption = QLabel(caption); self.caption.setWordWrap(True)
        v.addWidget(self.value); v.addWidget(self.caption)
        if on_click:
            self.setCursor(Qt.PointingHandCursor)
            from .motion import lift                 # 4.241.0 (LF2): a number that opens something lifts and shows its arrow
            lift(self, self._hover)
        if tip:
            self.setToolTip(tip)
        self.set(value, caption, tone)
        _RESTYLE.add(self)

    def retheme(self):
        self._pt = None
        self.set(self.value.text())

    def set(self, value, caption=None, tone=None):
        t = tokens()
        self.tone = tone or getattr(self, "tone", "accent")
        fg = t.get(self.tone, t["accent"])
        self.value.setText(str(value))
        if caption is not None:
            self.caption.setText(caption)
        self.setStyleSheet(f"QFrame#tile{{background:{t['surface']};border:1px solid {t['border']};border-left:4px solid {fg};"
                           f"border-radius:{RADIUS['card']}px;}} QLabel{{background:transparent;}}")
        self.caption.setStyleSheet(f"color:{t['muted']};font-size:{TYPE['small']}pt;font-weight:600;")
        self._fit()

    def value_pt(self, width=None):
        """3.20.3: the number's size, as large as fits the tile: "1240 of 1500" steps down so it never runs into the edge."""
        w = (width if width is not None else self.width()) - SPACE["l"] * 2 - 6
        txt = self.value.text()
        pt = TYPE["display"] + 4
        while pt > TYPE["title"]:
            f = QFont(self.value.font()); f.setPointSizeF(pt); f.setWeight(QFont.DemiBold)
            if QFontMetrics(f).horizontalAdvance(txt) <= w:
                break
            pt -= 1
        return pt

    def _fit(self):
        fg = tokens().get(self.tone, tokens()["accent"])
        pt = self.value_pt() if self.width() > 60 else TYPE["display"] + 4
        if getattr(self, "_pt", None) != (pt, fg):
            self._pt = (pt, fg)
            self.value.setStyleSheet(f"color:{fg};font-size:{pt}pt;font-weight:600;")

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._fit()

    def mouseReleaseEvent(self, e):
        if self.on_click and e.button() == Qt.LeftButton:
            self.on_click()
        super().mouseReleaseEvent(e)

    ARROW = "  \u2192"

    def _hover(self, on):
        """4.241.0: the caption shows an arrow while the pointer is on a number that opens something."""
        txt = self.caption.text()
        if txt.endswith(self.ARROW):
            txt = txt[:-len(self.ARROW)]
        self.caption.setText(txt + self.ARROW if on else txt)


class StackBar(QWidget):
    """2.62.0: parts of a whole as one rounded bar: segments [(count, token, label)], with a legend under it."""

    def __init__(self, height=14):
        super().__init__()
        self.segments = []
        self.bar_h = height
        self.setMinimumHeight(height + 2)
        self.setMinimumWidth(120)

    def set(self, segments):
        self.segments = [(max(0, int(n or 0)), tok, lab) for n, tok, lab in segments]
        total = sum(n for n, _t, _l in self.segments)
        self.setToolTip("\n".join(f"{lab}: {n}" for n, _t, lab in self.segments if n) if total else "")
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        t = tokens()
        w, h = self.width(), self.bar_h
        y = (self.height() - h) / 2
        clip = QPainterPath(); clip.addRoundedRect(0, y, w, h, h / 2, h / 2)
        p.setClipPath(clip)
        p.fillRect(0, int(y), w, h, QColor(t["surface2"]))
        total = sum(n for n, _t, _l in self.segments)
        x = 0.0
        for n, tok, _lab in self.segments:
            if not n or not total:
                continue
            seg = w * n / total
            p.fillRect(int(x), int(y), int(round(x + seg)) - int(x), h, QColor(t.get(tok, t["accent"])))
            x += seg
        p.end()


def legend(segments):
    """A row of colored marks and labels for a StackBar ("Placed 41", "Not placed 3")."""
    w = QWidget()
    h = QHBoxLayout(w); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(SPACE["l"])
    t = tokens()
    for n, tok, lab in segments:
        l = QLabel(f"<span style='color:{t.get(tok, t['accent'])}'>\u25a0</span> {lab} {n}")
        l.setStyleSheet(f"color:{t['muted']};font-size:{TYPE['small']}pt;background:transparent;")
        h.addWidget(l)
    h.addStretch(1)
    return w


class sheet_aside:
    """4.59.4 (Nicholas 2026-11-23 14:24, the open stability items): build a window with the application's style sheet
    set aside, and put the sheet back once, at the end. With the sheet on, Qt worked the whole sheet out again for every
    part each time a part was put inside another (about 3,300 times for the main window), which was most of the start."""

    def __init__(self, app):
        self.app, self.sheet = app, ""

    def __enter__(self):
        self.sheet = self.app.styleSheet()
        if self.sheet:
            self.app.setStyleSheet("")
        self._waits(False)
        return self

    def __exit__(self, *_a):
        if self.sheet:
            self.app.setStyleSheet(self.sheet)
        self._waits(True)
        return False

    def _waits(self, on):
        style = getattr(self.app, "_sk_style", None)           # 4.383.0 (D46): motion._Waits
        if style is not None:
            style.waits(on)
