"""Graphics Review's look: Stationkeeper's own dark design (skqt/design.py, the DARK tokens), his ask 2026-12-15
10:26 MT: "Graphics review needs to be in dark mode like stationkeeper". The Files panel is Stationkeeper's navy menu
(his ask 2026-12-14 22:14 MT: it "needs to look different from where the work is done"); the picture sits on the dark
page surround; Comments is a dark panel. Decision colors keep their meaning in Stationkeeper's ok and critical colors:
Approved As-Is solid green, Approved with Changes green on dark green, Not Approved red on dark red."""
import grmodel as M
from skqt.design import DARK

def use(T):
    """Write the look from a set of tokens: DARK for the Graphics Review zip, the theme in use inside Stationkeeper
    (4.287.0 review: the in-app page follows light or dark like every other page)."""
    global NAVY, NAVY_LINE, ORANGE, INK, MUTED, PAGE, SURROUND, CARD, CARD_TEXT, CARD_MUTED, BLUE, CURRENT, LOCKED
    global DECISION_FILL, DECISION_TEXT, SHEET, TOKENS
    TOKENS = T
    NAVY = T["rail"]                     # the Files panel: Stationkeeper's left-hand menu
    NAVY_LINE = T["rail_rule"]
    ORANGE = T["go"]                     # the plus; 4.240.0: Stationkeeper's go color (LF1, the same orange in both apps)
    INK = T["text"]
    MUTED = T["muted"]
    PAGE = T["bg"]
    SURROUND = T["page"]                 # around the picture
    CARD = T["surface2"]                 # a file's card on the navy
    CARD_TEXT = T["text"]
    CARD_MUTED = T["muted"]
    BLUE = T["accent"]
    CURRENT = T["ok"]
    LOCKED = T["crit"]

    DECISION_FILL = {M.APPROVED_AS_IS: (T["ok"], T["accent_fg"]), M.WITH_CHANGES: (T["ok_soft"], T["ok"]),
                     M.NOT_APPROVED: (T["crit_soft"], T["crit"]), M.NO_DECISION: (T["head_soft"], T["muted"])}
    DECISION_TEXT = {M.APPROVED_AS_IS: "#69db7c", M.WITH_CHANGES: "#b2f2bb", M.NOT_APPROVED: "#ffa8a8",
                     M.NO_DECISION: "#adb5bd"}         # plain colored words on the navy Decision List

    SHEET = f"""
    QMainWindow, QWidget#center {{ background: {PAGE}; }}
    QWidget#header {{ background: {T['surface']}; border-bottom: 1px solid {T['border']}; }}
    QWidget#files {{ background: {NAVY}; }}
    QLabel#filesHead, QLabel#dlHead {{ color: #ffffff; font-weight: 700; letter-spacing: 1px; }}
    QFrame#fileCard {{ background: {CARD}; border-radius: 6px; border: 1px solid {T['rail_ring']}; border-left: 4px solid {CARD}; }}
    QFrame#fileCard[current="true"] {{ border-left: 4px solid {T['rail_sel_bar']}; }}
    QFrame#fileCard QLabel {{ background: transparent; }}
    QLabel#cardTitle {{ color: {CARD_TEXT}; font-weight: 700; font-size: 12.5px; }}
    QLabel#cardNo {{ color: {CARD_MUTED}; font-weight: 600; }}
    QToolButton#badge {{ background: {T['border']}; color: {T['text']}; border: none; border-radius: 8px; padding: 0 6px;
                        font-size: 11px; font-weight: 600; }}
    QToolButton#dots {{ border: none; color: {MUTED}; font-weight: 900; padding: 0 4px; background: transparent; }}
    QToolButton#dots::menu-indicator, QToolButton#badge::menu-indicator, QToolButton#effort::menu-indicator {{ image: none; width: 0; }}
    QLabel#tag {{ border-radius: 8px; padding: 1px 6px; font-size: 10.5px; font-weight: 600; }}
    QPushButton#openTag {{ background: {T['warn_soft']}; color: {T['warn']}; border: none; border-radius: 8px; padding: 1px 6px;
                          font-size: 10.5px; font-weight: 600; min-height: 0; }}
    QFrame#fileCard QLabel#lookTag {{ background: {BLUE}; color: {T['accent_fg']}; border-radius: 8px; padding: 1px 6px; font-size: 10.5px;
                      font-weight: 600; }}
    QLabel#dlName {{ color: #ced4da; }}
    QLabel#dlWhen {{ color: {T['rail_dim']}; font-size: 11px; }}
    QWidget#comments {{ background: {T['surface']}; }}
    QLabel#commentsHead {{ color: {INK}; font-weight: 700; }}
    QFrame#thread {{ background: {T['surface2']}; border: 1px solid {T['border']}; border-radius: 8px; }}
    QFrame#thread QLabel {{ background: transparent; }}
    QFrame#thread[current="true"] {{ border: 2px solid {BLUE}; }}
    QLabel#who {{ font-weight: 700; }}
    QLabel#when {{ color: {MUTED}; font-size: 11px; }}
    QToolButton#ack {{ border: none; color: {MUTED}; padding: 0 2px; background: transparent; }}
    QToolButton#ack[on="true"] {{ color: {BLUE}; font-weight: 700; }}
    QWidget#toolbar, QWidget#zoombar {{ background: rgba(6, 16, 31, 215); border: 1px solid {T['border_strong']};
                                        border-radius: 8px; }}
    QWidget#toolbar QToolButton, QWidget#zoombar QToolButton {{ color: #ffffff; border: none; border-radius: 5px;
                                                              padding: 4px; background: transparent; }}
    QWidget#toolbar QToolButton:checked {{ background: {BLUE}; }}
    QWidget#toolbar QToolButton:hover, QWidget#zoombar QToolButton:hover {{ background: rgba(255, 255, 255, 40); }}
    QLabel#zoomText {{ color: #ffffff; min-width: 44px; qproperty-alignment: AlignCenter; background: transparent; }}
    QLabel#lockLine {{ color: {T['warn']}; background: {T['warn_soft']}; border-radius: 6px; padding: 4px 10px; }}
    QFrame#news {{ background: {T['accent_soft']}; border: 1px solid {T['border_strong']}; border-radius: 6px; }}
    QFrame#news QLabel, QFrame#news QToolButton {{ background: transparent; border: none; color: {INK}; }}
    QLabel#saved {{ color: {CURRENT}; }}
    QLabel#saved[bad="true"] {{ color: {LOCKED}; }}
    QToolButton#effort {{ border: none; color: {MUTED}; font-size: 11px; background: transparent; }}
    QLabel#title {{ font-size: 17px; font-weight: 700; color: {INK}; }}
    QToolButton#collapse {{ border: none; font-size: 10px; padding: 2px; background: transparent; }}
    QFrame#floatThread {{ background: {T['surface']}; border: 1px solid {T['border_strong']}; border-radius: 8px; }}
    QLabel#menuRow:hover {{ background: {T['accent_soft']}; }}
    """


use(DARK)


def send_sheet():
    """Send Review: the accent color, its small arrow part of the same button."""
    T = TOKENS
    return ("QToolButton { background: %s; color: %s; border: none; border-radius: 6px; padding: 5px 26px 5px 12px; font-weight: 600; }"
            "QToolButton:disabled { background: %s; color: %s; }"
            "QToolButton::menu-button { border: none; border-left: 1px solid %s; width: 18px; }"
            % (BLUE, T["accent_fg"], T["head_soft"], T["muted"], T["surface"]))


def clear(layout):
    """Empty a layout at once (a widget left to deleteLater would still paint under the new ones)."""
    while layout.count():
        w = layout.takeAt(0).widget()
        if w is not None:
            w.hide()
            w.setParent(None)
            w.deleteLater()


def readable(color, bg=None):
    """A person's color as words on a panel: the same hue, lifted toward white on a dark panel, or toward black on a light
    one (4.356.0, open item D58), until it reads (WCAG AA 4.5) on bg (the thread card by default). Marks on the picture keep the color itself."""
    from skqt.design import contrast
    bg = bg or TOKENS["surface2"]
    h = color.lstrip("#")
    rgb = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    out, to = "#%02x%02x%02x" % tuple(rgb), 255 if contrast("#ffffff", bg) >= contrast("#000000", bg) else 0
    also = TOKENS["surface"] if (contrast("#ffffff", TOKENS["surface"]) >= 4.5) == (to == 255) else bg
    for step in range(10):
        if contrast(out, bg) >= 4.5 and contrast(out, also) >= 4.5:
            return out
        k = (step + 1) / 10
        out = "#%02x%02x%02x" % tuple(round(c + (to - c) * k) for c in rgb)
    return out


def decision_button_sheet(word):
    bg, fg = DECISION_FILL[word]
    return (f"QPushButton {{ background: {bg}; color: {fg}; border: 1px solid {bg}; border-radius: 6px; "
            f"padding: 4px 12px; font-weight: 600; }} QPushButton:disabled {{ background: {TOKENS['surface2']}; "
            f"color: {TOKENS['faint']}; border-color: {TOKENS['border']}; }} QPushButton:checked, QPushButton:checked:disabled "
            f"{{ background: {bg}; color: {fg}; border: 2px solid {INK}; }}")


def compare_sheet():
    T = TOKENS
    return (f"QPushButton {{ background: {T['surface2']}; color: {T['text']}; border: 1px solid {T['border']}; border-radius: 6px; "
            f"padding: 3px 12px; }} QPushButton:checked {{ background: {BLUE}; color: {T['accent_fg']}; border-color: {BLUE}; }}")


def tag_sheet(word):
    bg, fg = DECISION_FILL.get(word, DECISION_FILL[M.NO_DECISION])
    return f"background: {bg}; color: {fg};"


def esc(t):
    return (t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def when(at):
    """2026-12-14T21:40:00 as 'Dec 14, 9:40 PM'."""
    import datetime
    try:
        d = datetime.datetime.fromisoformat(at)
    except (TypeError, ValueError):
        return at or ""
    return d.strftime("%b %d, %I:%M %p").replace(" 0", " ")
