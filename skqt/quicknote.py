"""Add a Note (3.63.0; 4.330.0, his words 2026-12-23: "the add a note tool is valuable and should be more prominent"): the button at
the top right of every page, and Ctrl+Shift+N. It opens over the page and leaves the page as it was. The note, and three
optional things: a name, topics, and where to send it. Saved alone it waits under To Sort on Overview's Notes tab.
Started on a selected section, that section is offered.

open_note(host, text, target, run)   the box; with text given (tests) it is saved at once
SendTo(host, targets)                the places a note goes, as chips a person takes off again, and the menu that adds one
send_menu(menu, host, pick)          that menu; the Notes tab uses it too
quicknote.py and notebook.py hold the rules; nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLineEdit, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget

import diag
import effortrec as R
import quicknote as QN
from . import design as D
from .adaptive import FlowLayout
from .notetopicsview import Topics
from .titlecase import keep

LATER = "later"


def install(host):
    """The shortcut on the main window."""
    host.note_shortcut = __import__("keys").make("quick_note", host, lambda: open_note(host))   # 4.133.0: settable
    return host.note_shortcut


def _rec(host):
    return R.Record(host.ws.root) if getattr(host, "ws", None) is not None else None


def _sections(host):
    """3.83.0: the structure's sections, so a note can point at one now."""
    try:
        import outline_ops as O
        rv = getattr(host, "review", None)
        return O.labels(rv.M) if rv is not None else []
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return []


def _here(host):
    """3.83.0: the section selected on Review or Setup, when the note starts there."""
    try:
        cur = host.stack.currentWidget()
        if cur is getattr(host, "assign_page", None):
            return cur.section_panel.label
        if cur is getattr(host, "setups_page", None):
            return cur.cur
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return None


def places(host):
    """[(target, words)] a note can go to here."""
    rec = _rec(host)
    return [t for t in QN.targets(rec, _sections(host)) if t[0] != "effort"] if rec is not None else []


def send_menu(m, host, pick):
    """The places, in m: pick(target, words) is called with the one chosen."""
    m.clear()
    subs = {}
    for k, words in places(host):
        kind, _s, _to = k.partition(":")
        at = m
        if kind in ("section", "deliverable"):
            if kind not in subs:
                subs[kind] = m.addMenu({"section": "A Section", "deliverable": "A Deliverable's Discussion"}[kind])
            at, name = subs[kind], words.split(": ", 1)[-1]
        else:
            name = words
        at.addAction(name.replace("&", "&&"), lambda k=k, words=words: pick(k, words))
    return m


class SendTo(QWidget):
    def __init__(self, host, targets=()):
        super().__init__()
        from PySide6.QtWidgets import QMenu
        self.host, self.now = host, []
        self.flow = FlowLayout(self, D.SPACE["s"])
        self.btn = D.button("Choose...", "ghost", None, "Where the note is also needed. The note stays under Notes and says where it went")
        self.menu = QMenu(self.btn); self.menu.aboutToShow.connect(lambda: send_menu(self.menu, host, self.add)); self.btn.setMenu(self.menu)
        self.chips = []
        self.flow.addWidget(self.btn)
        names = dict(places(host))
        for k in targets:
            if k in names:
                self.add(k, names[k])

    def targets(self):
        return [k for k, _w in self.now]

    def add(self, key, words):
        if key.startswith("section:"):                     # one section, as before
            self.now = [x for x in self.now if not x[0].startswith("section:")]
        if key not in self.targets():
            self.now.append((key, words))
        self.draw()

    def take_off(self, key):
        self.now = [x for x in self.now if x[0] != key]
        self.draw()
        self.btn.setFocus()

    def draw(self):
        for c in self.chips:
            self.flow.removeWidget(c); c.hide(); c.deleteLater()
        self.flow.removeWidget(self.btn)
        self.chips = []
        for k, words in self.now:
            b = keep(QPushButton(words.replace("&", "&&") + "  \u00d7")); b.setProperty("kind", "chip"); b.setToolTip("Do not send it there")
            b.setAccessibleName(f"{words}. Press to take it off"); b.clicked.connect(lambda _c=False, k=k: self.take_off(k))
            self.chips.append(b); self.flow.addWidget(b)
        self.flow.addWidget(self.btn)


class NoteBox(QDialog):
    def __init__(self, host):
        super().__init__(host)
        self.host, self.made = host, None
        self.setWindowTitle("Add a Note"); self.setMinimumWidth(560)
        v = QVBoxLayout(self); v.setSpacing(D.SPACE["m"])
        self.box = QPlainTextEdit(); self.box.setPlaceholderText("What you heard, decided or need to remember"); self.box.setAccessibleName("The note")
        self.box.setMinimumHeight(130); self.box.setTabChangesFocus(True); v.addWidget(self.box, 1)
        f = QFormLayout(); f.setHorizontalSpacing(D.SPACE["m"]); f.setVerticalSpacing(D.SPACE["s"]); v.addLayout(f)
        self.name = QLineEdit(); self.name.setPlaceholderText("Optional. Left empty, it is the first words"); f.addRow("Name", self.name)
        self.topics = Topics(host, words="Choose..."); f.addRow("Topics", self.topics)
        here = _here(host)
        self.send_to = SendTo(host, ["section:" + here] if here else []); f.addRow("Send To", self.send_to)
        v.addWidget(D.label("Topics and Send To can wait: a note saved without a place is under To Sort on Overview, Notes.", "muted"))
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel); bb.accepted.connect(self.keep); bb.rejected.connect(self.reject); v.addWidget(bb)
        self.save_btn = bb.button(QDialogButtonBox.Save); self.save_btn.setEnabled(False)
        self.box.textChanged.connect(lambda: self.save_btn.setEnabled(bool(self.box.toPlainText().strip())))
        self.box.setFocus()

    def keep(self):
        self.made = _save(self.host, self.box.toPlainText(), self.send_to.targets(), self.name.text(), self.topics.ids())
        if self.made:
            self.accept()
        return self.made


def _save(host, text, targets, name="", topics=()):
    from . import sharedfacts as SF
    rec, who = _rec(host), SF.who() or None
    nid = QN.add(rec, text, who, name, topics, host.config_dir)
    if not nid:
        return None
    sent = [t for t in targets if QN.send_from_inbox(rec, nid, t, who=who)]
    diag.activity("quick_note", n=1)
    host.toast("Note saved" + (" and sent" if [t for t in sent if t != "effort"] else ". It is under To Sort on Overview, Notes" if not sent else ""))
    told(host)
    return nid


def told(host):
    """What shows notes shows the new one at once."""
    try:
        host.home_page.path.refresh()
    except Exception:  # noqa: BLE001  the page may not be built
        diag.swallowed()
    pg = getattr(host, "notes_page", None)
    if pg is not None and host.stack.currentWidget() is pg:
        pg.refresh()
    for pg, name in ((getattr(host, "assign_page", None), "section_panel"), (getattr(host, "setups_page", None), "panel")):
        if pg is not None and getattr(pg, name, None) is not None and getattr(pg, name).label:
            getattr(pg, name).fill()                # 3.83.0: the section's notes and the tray show it at once


def open_note(host, text=None, target=None, run=True):
    """The box over the page. With text given (tests) it is saved, and sent to target. Returns the note's id, or the box when
    run is False and no text is given."""
    if _rec(host) is None:
        host.status("Open an effort first: a note goes in an effort.")
        return None
    if text is not None:
        return _save(host, text, [] if target in (None, LATER) else [target])
    d = NoteBox(host)
    if not run:
        return d
    d.exec()
    return d.made
