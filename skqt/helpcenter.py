"""Help and support in Qt (2.81.0): the Settings card (Create a support file, Keyboard shortcuts, What's new), the
what's-new card after an update, the safe-start notice, and Ctrl+K, which finds pages, efforts, sentences and people
from anywhere."""
import os
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QTableWidget, QTableWidgetItem, QVBoxLayout, QAbstractItemView)
import diag
import supportfile as SF
from . import design as D

SHORTCUTS = [("Anywhere", "Ctrl+K", "Find a page, an effort, a piece or a person, or start a door, a new effort or a new program"),
             ("Anywhere", "Ctrl+Shift+F", "Note this: one line about the app, kept on this PC (when Help and support has it turned on); Ctrl+Enter in its box starts a thread or adds a place"),
             ("Anywhere", "Alt+click", "With the Note this box open: point the note at a control (a plain click works as always)"),
             ("Anywhere", "Ctrl+Shift+I", "Walk notes: the notes kept with Note this, and their export"),
             ("Anywhere", "Ctrl+F", "Find a piece by its words or number"),
             ("Anywhere", "F1", "The Guide, open at the page you are on"),
             ("Shred (on the page)", "R", "SOW (Work): the selected pieces go to the target section as requirements"),
             ("Shred (on the page)", "C", "Context: support for the last requirement you clicked"),
             ("Shred (on the page)", "G", "The customer's (counted, never answered)"),
             ("Shred (on the page)", "L / E", "L (Instructions) / M (Evaluation): requirements with that designation"),
             ("Shred (on the page)", "X or Delete", "Clear the decision"),
             ("Shred (on the page)", "J / S", "Join the selected pieces / split one"),
             ("Any page", "Ctrl+Z", "Undo the last change on the page (the top bar's Undo says what)"),
             ("Shred (on the page)", "Ctrl+click", "Select several pieces"),
             ("Shred (on the page)", "Ctrl+A", "Select every piece on the page (Select undecided: only those with no decision)"),
             ("Shred (on the page)", "P", "Graphic need: tag what needs a graphic, from the piece or the words you picked"),
             ("Shred (on the page)", "Escape", "Clear the selection, or stop drawing a box for missed text")]


def support_card(host):
    card = D.Card("Help and support", "Get help without sending any document content.",
                  actions=[D.button("Guide", "primary", lambda: __import__("skqt.guide", fromlist=["x"]).open_guide(host, "start")),
                           D.button("Keyboard shortcuts", None, lambda: __import__("skqt.keyspage", fromlist=["x"]).open_section(host)),   # 4.133.0
                           D.button("Walk notes...", None, lambda: host.open_notes()),
                           D.button("Create a support file...", None, lambda: make_support_file(host))])
    lab = card.add(D.label("The support file holds versions, the content-free logs and the checks, for whoever maintains "
                           "Stationkeeper. It holds no document text, terms, names, file names or folder paths. You save it "
                           "and decide who gets it.", "muted"))
    lab.setWordWrap(True)
    from PySide6.QtWidgets import QCheckBox
    card.note_on = card.add(QCheckBox("Note this: Ctrl+Shift+F on any page keeps one line about the app, on this PC"))
    if __import__("scifbuild").has("skqt.notethis"):   # 4.256.0 (SR3): the SCIF build has no Note this
        from . import notethis as NT                   # 4.103.0: Note this ships turned off
        card.note_on.setChecked(NT.is_on()); card.note_on.toggled.connect(NT.set_on)
    import secure
    if secure.ACTIVE:                                  # 2.97.0: SCIF-ready keeps no logs, so there is nothing to send
        for b in card.findChildren(type(D.button("x", None, None))):
            if b.text().startswith("Create a support file") or b.text().startswith("Walk notes"):
                b.setVisible(False)
        card.note_on.setVisible(False)
        lab.setText("SCIF-ready: Stationkeeper keeps no logs and makes no support files. Describe a problem to whoever "
                    "maintains Stationkeeper in words, without document content.")
    return card


def support_blocked():
    """2.97.0: why a support file cannot be made now ('' when it can)."""
    import secure
    if secure.ACTIVE:
        return "SCIF-ready: Stationkeeper makes no support files and keeps no logs."
    if not secure.feedback_ok():
        return "No support file while an effort marked above CUI is open. Close it first."
    return ""


def make_support_file(host, path=None, extra=None):
    import app_gui
    import datetime
    why = support_blocked()
    if why:
        host.status(why)
        return None
    if path is None:
        name = f"Stationkeeper support {datetime.date.today().isoformat()}.zip"
        path, _ = QFileDialog.getSaveFileName(host, "Save the support file", os.path.join(os.path.expanduser("~"), name), "Zip (*.zip)")
        if not path:
            return None
    try:
        import updatepack as U
        from . import updates as UP
        pc = U.check_files(UP.app_dir())
    except Exception:
        diag.swallowed()
        pc = None
    try:
        from PySide6 import __version__ as qtv
    except Exception:
        qtv = ""
    res = SF.make(path, app_gui.APP_VERSION, app_gui.LOG_DIR, settings=app_gui.load_settings() or {}, program_check=pc,
                  health=getattr(host.safety, "issues", []) if hasattr(host, "safety") else [], data_why=getattr(app_gui, "DATA_WHY", ""),
                  qt_version=qtv, extra=extra)
    diag.activity("support_file_made", files=len(res["files"]))
    host.toast(f"Support file saved: {os.path.basename(path)}")
    return res


def show_shortcuts(host, run=True):
    d = QDialog(host); d.setWindowTitle("Keyboard shortcuts"); d.setMinimumSize(640, 460)
    v = QVBoxLayout(d)
    t = QTableWidget(len(SHORTCUTS), 3); t.setHorizontalHeaderLabels(["Where", "Keys", "What it does"])
    t.verticalHeader().setVisible(False); t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    for r, row in enumerate(SHORTCUTS):
        for c, val in enumerate(row):
            t.setItem(r, c, QTableWidgetItem(val))
    t.setColumnWidth(0, 160); t.setColumnWidth(1, 110); t.horizontalHeader().setStretchLastSection(True)
    v.addWidget(t)
    bb = QDialogButtonBox(QDialogButtonBox.Close); bb.rejected.connect(d.reject); v.addWidget(bb)
    d.table = t
    if run:
        d.exec()
    return d


def notes_area(notes):
    """4.23.2: versions and their notes in an area that scrolls (many versions at once ran off the screen)."""
    from PySide6.QtWidgets import QFrame, QScrollArea, QWidget
    inner = QWidget(); v = QVBoxLayout(inner); v.setSpacing(D.SPACE["s"])
    for ver, items in notes:
        v.addWidget(D.label(ver, "title"))
        for it in items:
            lab = D.label("\u2022  " + it); lab.setWordWrap(True); v.addWidget(lab)
    v.addStretch(1)
    area = QScrollArea(); area.setWidgetResizable(True); area.setFrameShape(QFrame.NoFrame); area.setWidget(inner)
    return area


def fit_screen(d, host, width=640, most=0.8, cap=680):
    """A window no taller than most of the screen it opens on (and never more than cap)."""
    from PySide6.QtWidgets import QApplication
    scr = (host.screen() if host is not None and hasattr(host, "screen") else None) or QApplication.primaryScreen()
    room = scr.availableGeometry().height() if scr is not None else 900
    h = int(min(cap, most * room))
    d.setMaximumHeight(int(most * room))
    d.resize(width, min(h, max(260, d.sizeHint().height() + 40)))
    return d.height()


def show_whats_new(host, last=None, run=True):
    """The card after an update (last: the version before). Returns the dialog, or None when there is nothing new."""
    import app_gui
    notes = SF.whats_new(last, app_gui.APP_VERSION)
    if not notes:
        return None
    d = QDialog(host); d.setWindowTitle(f"What's new in Stationkeeper {app_gui.APP_VERSION}"); d.setMinimumWidth(560)
    v = QVBoxLayout(d)
    d.area = notes_area(notes)                               # 4.23.2: the notes scroll; OK stays in view
    v.addWidget(d.area, 1)
    bb = QDialogButtonBox(QDialogButtonBox.Ok); bb.accepted.connect(d.accept); v.addWidget(bb)
    fit_screen(d, host)
    d.notes = notes
    if run:
        d.exec()
    return d


def after_update(host, run=True):
    """At start: when the version changed since the last start, show what's new once."""
    import app_gui
    st = app_gui.load_settings() or {}
    last = st.get("last_version", "")
    st["last_version"] = app_gui.APP_VERSION
    app_gui.save_settings(st)
    if last and last != app_gui.APP_VERSION:
        return show_whats_new(host, last, run=run)
    return None


# ---------------------------------------------------------------- Ctrl+K
class Finder(QDialog):
    """Type to find a page, an effort, a sentence or a person, or something to do; Enter goes there. 4.52.0: it lists only what
    can run now, and never a line that is greyed out."""

    def __init__(self, host):
        super().__init__(host)
        self.host = host
        self.setWindowTitle("Find"); self.setMinimumSize(680, 460)
        v = QVBoxLayout(self)
        self.box = QLineEdit(); self.box.setPlaceholderText(placeholder(host))
        v.addWidget(self.box)
        self.list = QListWidget(); v.addWidget(self.list, 1)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)       # a long line ends in "..."; its tip has it all
        v.addWidget(D.label("Enter opens it. Esc closes.", "muted"))
        self.box.textChanged.connect(self.fill)
        self.box.returnPressed.connect(self.go)
        self.list.itemActivated.connect(lambda _i: self.go())
        self.entries = self.collect()
        self.fill("")

    def collect(self):
        from . import gotopages as GP
        h = self.host
        out = [("Page", t, sub, ("page", k)) for t, sub, k in GP.pages(h, lambda k: page_now(h, k))]   # 4.357.0: one line a page
        out += do_entries(h)                 # 4.52.0: the doors, a new effort or program, Connect
        import homes as HM                   # 4.51.0: Unfiled only while it holds work from before, by the name it shows
        out += [(("Program", n, "Open this program", ("effort", n)) if (h.efforts.get(n) or {}).get("program")   # 4.50.0
                 else ("Effort", HM.shown_name(h.efforts, n), "Open it", ("effort", n)) if (h.efforts.get(n) or {}).get("unfiled")
                 else ("Effort", n, "Kept from Quick tools. Open it", ("effort", n)) if (h.efforts.get(n) or {}).get("quick")   # 4.93.0
                 else ("Effort", n, "Open this effort", ("effort", n))) for n in h.efforts.names() if not (h.efforts.get(n) or {}).get("archived")
                and (not (h.efforts.get(n) or {}).get("unfiled") or HM.holds_work(h.efforts))]
        if h.review is not None:
            out += [("Piece", f"{it['id']}  {it['text'][:90]}", (it.get("decision") or "Undecided") + (f" · {it['map']}" if it.get("map") else ""),
                     ("sentence", it["id"])) for it in h.review.M.items]
        try:
            out += [("Person", n, "Pieces assigned to them", ("person", n)) for n in (h.people() if h.review is not None else [])]
        except Exception:
            diag.swallowed()
        return out

    def fill(self, text):
        q = (text or "").casefold().split()
        self.list.clear()
        shown = 0
        from .gotopages import old_name, rank            # 4.357.0: the page named comes before one that only mentions it
        now, opens = old_name(text)                      # 4.363.0: an old name finds the page that does its job now, first
        for kind, title, sub, act in sorted(self.entries, key=lambda e: -1 if e[3] == ("page", now) else rank(e[1], text)):
            hay = f"{kind} {title} {sub}".casefold()
            if act == ("page", now):
                act, hay = ("page", opens), text.casefold()
            if all(w in hay for w in q):
                it = QListWidgetItem(f"{kind:<9}{title}    {sub}"); it.setData(Qt.UserRole, act); it.setToolTip(sub)
                self.list.addItem(it)
                shown += 1
                if shown >= 200:
                    break
        if self.list.count():
            self.list.setCurrentRow(0)

    def go(self, act=None):
        if act is None:
            it = self.list.currentItem()
            if it is None:
                return None
            act = it.data(Qt.UserRole)
        h = self.host
        kind, val = act
        if kind == "page":
            h.go(val)
        elif kind == "do":
            run_do(h, val)
        elif kind == "effort":
            h.open_effort(val)
        elif kind == "sentence":
            h.go("assign"); h.assign_page.select(val)
        elif kind == "person":
            h.go("assign")
            h.status(f"Pieces assigned to {val}: " + str(sum(1 for x in h.review.M.items if val in (x.get("owner") or "")))
                     if h.review is not None else f"{val}")
        diag.activity("finder_used")
        self.accept()
        return act


RETIRED = ("tools",)          # 4.158.0 (QT2): Quick tools retired; its page is the engine of loosetools only


def page_now(h, key):
    """4.52.0 (decision 63): a page is listed only when it can open now: not blocked for this person; with nothing open
    only a page that needs no effort (Calendar and Tasks once an effort exists); with a program open none of an
    effort's steps or Overview tabs."""
    import programs as PG
    from .mainwin import MainWindow
    from . import programsview as PV
    import menufocus as MF
    if key in MF.OFF:                                      # 4.355.0: a page turned off is not found either
        return False
    if key not in getattr(h, "pages", {}) or h.blocked(key) is not None or key in RETIRED:
        return False
    if h.ws is None:
        return key in MainWindow.NO_EFFORT or key == "overview" or (key in ("calendar", "tasks") and bool(PG.effort_names(h.efforts)))
    return not PV.hidden_page(h, key)


def do_entries(h):
    """The things Ctrl+K can start now: the doors this home has, a new effort, a new program, Connect."""
    import doors as DR
    from . import doorsview as DV
    words = {"acronyms": "Open a document with Acronyms", "shred": "Shred a customer document to setup", "check": "Check a document"}
    out = [("Do", words[k], DR.WHAT[k], ("do", "door:" + k)) for k in DR.for_home(DV.kind_now(h))]
    out += [("Do", "Start an effort", "Its name and where it is saved", ("do", "new_effort")),
            ("Do", "Start a program", "A program holds program documents; a name only", ("do", "new_program")),
            ("Do", "Connect", "Global from a file someone sent", ("do", "connect"))]
    return out


def run_do(h, val):
    if val.startswith("door:"):
        from . import doorsview as DV
        return DV.choose(h, val.split(":", 1)[1])
    if val == "new_effort":
        return h.efforts_page.add_effort()
    if val == "new_program":
        from .programsview import new_program
        return new_program(h)
    if val == "connect":
        from .datummark import connect_file
        return connect_file(h)
    return None


def placeholder(h):
    if h.ws is None:
        return "A page, a door, an effort or a program, Start an effort, Connect"
    return "A page, a door, an effort, a piece's words or number, a person"


def open_finder(host, run=True):
    f = Finder(host)
    if run:
        f.exec()
    return f
