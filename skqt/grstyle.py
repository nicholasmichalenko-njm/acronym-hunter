"""Graphics Review's look: colors and one style sheet. The Files panel is a dark navy library (his ask 2026-12-14
22:14 MT: it "needs to look different from where the work is done"); the picture sits on a dark surround; Comments
is light. Decision colors: Approved As-Is solid green, Approved with Changes light green, Not Approved light red."""
import grmodel as M

NAVY = "#243042"
NAVY_LINE = "#3a4a63"
ORANGE = "#f08c00"
INK = "#1f2933"
MUTED = "#6b7785"
PAGE = "#f4f6f9"
CARD = "#ffffff"
BLUE = "#1971c2"
CURRENT = "#2b8a3e"
LOCKED = "#c92a2a"

DECISION_FILL = {M.APPROVED_AS_IS: ("#2b8a3e", "#ffffff"), M.WITH_CHANGES: ("#d3f9d8", "#1b5e20"),
                 M.NOT_APPROVED: ("#ffe3e3", "#a61e1e"), M.NO_DECISION: ("#e9ecef", "#495057")}
DECISION_TEXT = {M.APPROVED_AS_IS: "#69db7c", M.WITH_CHANGES: "#b2f2bb", M.NOT_APPROVED: "#ffa8a8",
                 M.NO_DECISION: "#adb5bd"}         # plain colored words on the navy Decision List

SHEET = f"""
QMainWindow, QWidget#center {{ background: {PAGE}; }}
QWidget#files {{ background: {NAVY}; }}
QLabel#filesHead, QLabel#dlHead {{ color: #ffffff; font-weight: 700; letter-spacing: 1px; }}
QFrame#fileCard {{ background: {CARD}; border-radius: 6px; border-left: 4px solid {CARD}; }}
QFrame#fileCard[current="true"] {{ border-left: 4px solid {BLUE}; }}
QLabel#cardTitle {{ color: {INK}; font-weight: 700; font-size: 12.5px; }}
QLabel#cardNo {{ color: {MUTED}; font-weight: 600; }}
QToolButton#badge {{ background: #e9ecef; color: #495057; border: none; border-radius: 8px; padding: 0 6px;
                    font-size: 11px; font-weight: 600; }}
QToolButton#dots {{ border: none; color: {MUTED}; font-weight: 900; padding: 0 4px; }}
QToolButton#dots::menu-indicator, QToolButton#badge::menu-indicator {{ image: none; width: 0; }}
QLabel#tag {{ border-radius: 8px; padding: 1px 6px; font-size: 10.5px; font-weight: 600; }}
QPushButton#openTag {{ background: #fff4e6; color: #d9480f; border: none; border-radius: 8px; padding: 1px 6px;
                      font-size: 10.5px; font-weight: 600; }}
QLabel#dlName {{ color: #ced4da; }}
QLabel#dlWhen {{ color: #8792a2; font-size: 11px; }}
QWidget#comments {{ background: #ffffff; }}
QLabel#commentsHead {{ color: {INK}; font-weight: 700; }}
QFrame#thread {{ background: #ffffff; border: 1px solid #dee2e6; border-radius: 8px; }}
QFrame#thread[current="true"] {{ border: 2px solid {BLUE}; }}
QLabel#who {{ font-weight: 700; }}
QLabel#when {{ color: {MUTED}; font-size: 11px; }}
QToolButton#ack {{ border: none; color: {MUTED}; padding: 0 2px; }}
QToolButton#ack[on="true"] {{ color: {BLUE}; font-weight: 700; }}
QWidget#toolbar, QWidget#zoombar {{ background: rgba(33, 37, 41, 190); border-radius: 8px; }}
QWidget#toolbar QToolButton, QWidget#zoombar QToolButton {{ color: #ffffff; border: none; border-radius: 5px;
                                                          padding: 4px; }}
QWidget#toolbar QToolButton:checked {{ background: {BLUE}; }}
QWidget#toolbar QToolButton:hover, QWidget#zoombar QToolButton:hover {{ background: rgba(255, 255, 255, 40); }}
QLabel#zoomText {{ color: #ffffff; min-width: 44px; qproperty-alignment: AlignCenter; }}
QLabel#lockLine {{ color: #5c3c00; background: #fff3bf; border-radius: 6px; padding: 4px 10px; }}
QLabel#saved {{ color: {CURRENT}; }}
QLabel#saved[bad="true"] {{ color: {LOCKED}; }}
QToolButton#effort {{ border: none; color: {MUTED}; font-size: 11px; }}
QLabel#title {{ font-size: 17px; font-weight: 700; color: {INK}; }}
QToolButton#collapse {{ border: none; font-size: 10px; padding: 2px; }}
"""


def clear(layout):
    """Empty a layout at once (a widget left to deleteLater would still paint under the new ones)."""
    while layout.count():
        w = layout.takeAt(0).widget()
        if w is not None:
            w.hide()
            w.setParent(None)
            w.deleteLater()


def decision_button_sheet(word):
    bg, fg = DECISION_FILL[word]
    return (f"QPushButton {{ background: {bg}; color: {fg}; border: 1px solid {bg}; border-radius: 6px; "
            f"padding: 4px 12px; font-weight: 600; }} QPushButton:disabled {{ background: #e9ecef; color: #adb5bd; "
            f"border-color: #e9ecef; }} QPushButton:checked, QPushButton:checked:disabled {{ background: {bg}; "
            f"color: {fg}; border: 2px solid {INK}; }}")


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
