"""Programs in the window (4.50.0): what changes while a program is open, and the Programs view of All Efforts.

A program (programs.py) opens on its Overview, which shows the program's name, a Program pill, how many program
documents it holds, Add documents and (4.52.0) the doors a program has as a row: Acronyms and Check a document; nothing
of an effort's. The menu leaves out the effort's steps, the Calendar and Tasks (programs.OUT); the Working on box lists
the efforts, then the programs after a line. On All Efforts, the Programs view shows one card per program, + New program
(a name only). 4.338.0: nothing switches an effort to a program or back; Move To carries documents across. Every function that would ask takes the answer (tests). Rules only (No AI); nothing
leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QInputDialog, QMenu, QVBoxLayout, QWidget

import diag
import programs as PG
from . import design as D

def is_open(w):
    """A program is open in window w."""
    return getattr(w, "ws", None) is not None and PG.is_program(w.efforts, getattr(w, "effort_name", ""))


def on_open(w, name):
    """The page a home opens on: the Overview for a program, Shred for an effort (as before)."""
    return "overview" if PG.is_program(w.efforts, name) else "assign"


def hidden_head(w, head):
    """A menu entry a program never shows (its pages show no effort tabs or step title while a program is open)."""
    return head in PG.OUT and is_open(w)


def tabs_for(w, head, step, tabs):
    """The page tabs to show: none on a program's Overview, and none of an effort step's while a program is open."""
    if is_open(w) and (head == "home" or head in PG.OUT):
        return None
    if is_open(w) and tabs:                                  # MP1 (call e): Submit's Submission Check stays out, as it was
        tabs = [t for t in tabs if t[0] not in PG.OUT]
        from .menudef import SHOWN_AS
        here = any(k in (step, SHOWN_AS.get(step)) for k, _t in tabs)   # a page of a tab left out shows no row
        return tabs if len(tabs) > 1 and here else None
    return tabs


def hidden_page(w, page):
    """A page where-you-were does not go back to while a program is open: an effort step's page, or an Overview tab."""
    if not is_open(w):
        return False
    from .mainwin import HEAD_OF, RAIL_OF
    return RAIL_OF.get(page, HEAD_OF.get(page, page)) in PG.OUT or (HEAD_OF.get(page) == "home" and page != "overview")


def fill_box(box, registry, names):
    """The Working on box: the efforts (and Unfiled while it holds work from before) first, then a line, then the programs."""
    box.clear()
    progs = [n for n in names if PG.is_program(registry, n)]
    box.addItems([n for n in names if n not in progs])
    if progs:
        box.insertSeparator(box.count())
        box.addItems(progs)


class ProgramPanel(QWidget):
    """What the Overview shows while a program is open."""

    def __init__(self, host):
        super().__init__()
        self.host = host
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["m"])
        head = QHBoxLayout(); head.setSpacing(D.SPACE["m"]); v.addLayout(head)
        self.name = D.label("", "title", wrap=False); head.addWidget(self.name)
        self.pill = D.Pill("Program", "head"); head.addWidget(self.pill); head.addStretch(1)
        self.count = D.label("", "muted"); v.addWidget(self.count)
        row = QHBoxLayout(); row.setSpacing(D.SPACE["s"]); v.addLayout(row)
        self.add_btn = D.button("Add Documents", "primary", lambda: host.go("library"), "The program documents: add, read and keep their versions")
        row.addWidget(self.add_btn); row.addStretch(1)
        from .landing import DoorRow                             # 4.52.0: the doors a program has, as a row (decision 80)
        self.doors = DoorRow(host, "program"); v.addWidget(self.doors)
        v.addStretch(1)

    def refresh(self):
        h = self.host
        s = PG.summary(h.efforts, h.effort_name)
        self.name.setText(h.effort_name)
        self.count.setText(PG.count_text(s["documents"]))
        return s


# ------------------------------------------------------------------ All Efforts: the Programs view
class ProgramCard(QFrame):
    def __init__(self, page, s, current=False):
        super().__init__()
        self.page, self.s = page, s
        self.setObjectName("pcard"); self.setFixedWidth(330); self.setCursor(Qt.PointingHandCursor)
        t = D.tokens()
        self.setStyleSheet(f"QFrame#pcard{{background:{t['surface']};border:1px solid {t['accent'] if current else t['border']};"
                           f"border-radius:{D.RADIUS['card'] + 2}px;}} QFrame#pcard QLabel{{background:transparent;}}")
        v = QVBoxLayout(self); v.setContentsMargins(D.SPACE["m"], D.SPACE["m"], D.SPACE["m"], D.SPACE["m"]); v.setSpacing(6)
        top = QHBoxLayout(); top.setSpacing(D.SPACE["s"]); v.addLayout(top)
        nm = D.label(s["name"], "title"); nm.setWordWrap(True); top.addWidget(nm, 1)
        top.addWidget(D.Pill("Program", "head"), 0, Qt.AlignTop)
        if s["missing"]:
            v.addWidget(D.Pill("Its folder is not on this PC", "crit"))
        else:
            v.addWidget(D.label(PG.count_text(s["documents"]), "muted"))

    def menu(self):
        m = QMenu(self)
        host, name = self.page.host, self.s["name"]
        m.addAction("Open", lambda: open_program(host, name))
        return m

    def contextMenuEvent(self, e):
        self.menu().exec(e.globalPos())

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and not self.s["missing"]:
            from PySide6.QtCore import QTimer
            QTimer.singleShot(0, lambda n=self.s["name"], h=self.page.host: open_program(h, n))
            e.accept()
            return
        super().mouseReleaseEvent(e)


def fill_view(page, current=""):
    """The Programs view's cards into page.flow; returns the names shown."""
    reg = page.host.efforts
    shown = []
    for n in PG.names(reg):
        c = ProgramCard(page, PG.summary(reg, n), current=(n == current))
        page.cards[n] = c
        page.flow.addWidget(c)
        shown.append(n)
    return shown


def _refresh(host):
    host.fill_efforts()
    pg = getattr(host, "efforts_page", None)
    if pg is not None:
        pg.refresh()


def new_program(host, name=None):
    """Start a program: a name only (asked again, with the reason, until it can be used), then the program is made and
    opened. name (tests): the name typed. Returns the name, or None."""
    import app_gui
    if name is None:
        why, text = "", ""
        while True:
            text, ok = QInputDialog.getText(host, "Start a program", (why + "\n\n" if why else "") + "The program's name:", text=text)
            if not ok:
                return None
            why = PG.check_name(host.efforts, text)
            if not why:
                name = text
                break
    why = PG.check_name(host.efforts, name)
    if why:
        host.status(why)
        return None
    name = PG.create(host.efforts, app_gui.DATA_DIR, name)
    __import__("globalsets").start(host.config_dir, (host.efforts.get(name) or {}).get("path", ""), "programs")   # 4.332.0
    diag.activity("program_created")
    host.fill_efforts()
    open_program(host, name)
    host.toast(f"{name} is ready. Add its program documents in Documents.")
    return name


def open_program(host, name):
    if (host.ws is None or host.effort_name != name) and not host.open_effort(name):
        return False
    host.effort_box.setCurrentText(name)
    host.go("overview")
    return True
