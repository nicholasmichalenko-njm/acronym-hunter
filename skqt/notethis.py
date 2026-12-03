"""Note this (4.103.0, N1 of claude/stationkeeper-note-this-direction.md): one key on any page (Ctrl+Shift+F) opens a
small box where the person is working. One line, Enter, and the box is gone: the page, the selection and the keys are as
they were. No window, no page change, no question that must be answered. The app adds the stamp (walknotes.stamp): the
page and its tab, the page before it and how long ago, the kind of thing selected, what kind of home is open.

Off until Settings > Help and support turns it on (the direction's default: it ships turned off). Ctrl+Shift+I, which
opened Issues and ideas, opens the list of notes (skqt/walkview). Kind is offered beside the line and never required.

4.104.0 (N2): while the box is open, a click on a control in the main window does not press it; it goes on the note as
what the note points at (skqt/pointat). A second click points at the other control instead."""
import time

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QComboBox, QFrame, QGraphicsView, QHBoxLayout, QLineEdit,
                               QTabBar, QVBoxLayout)

import diag
import issuelog as IL
import walknotes as WN
from . import design as D
from . import pointat as PA

KEY = "Ctrl+Shift+F"
LIST_KEY = "Ctrl+Shift+I"
SETTING = "note_this"
OFF = "Note this is turned off. Settings > Help and support turns it on."
THING = {"assign": "piece"}       # by the menu entry: Shred holds pieces; a page of acronyms finds, of styles styles; else a row


def is_on():
    from .modes import settings
    return bool(settings().get(SETTING))


def set_on(on):
    from .modes import save
    save(**{SETTING: bool(on)})
    diag.activity("note_this_switched")
    return bool(on)


def _key_of(host, widget):
    key = next((k for k, pg in getattr(host, "pages", {}).items() if pg is widget), "")
    if not key and widget is getattr(host, "notice_page", None) and getattr(widget, "why", None):
        key = widget.why.get("step", "")
    return key


def _title(key):
    from .mainwin import TITLES
    return TITLES.get(key, ("", ""))[0]


def install(host):
    """The two keys on the main window, and the record of which page the person came from."""
    host.note_this_key = QShortcut(QKeySequence(KEY), host, activated=lambda: open_box(host))
    host.notes_key = QShortcut(QKeySequence(LIST_KEY), host, activated=lambda: host.open_notes())
    host._note_here, host._note_before = ("", time.monotonic()), ("", 0.0)

    def moved(_i):
        key = _key_of(host, host.stack.currentWidget())
        if key != host._note_here[0]:
            host._note_before, host._note_here = host._note_here, (key, time.monotonic())
    host.stack.currentChanged.connect(moved)
    return host.note_this_key


def _selected(host, page, entry, key):
    """(kind, how many) of what is selected on the page: never its words."""
    fw = QApplication.focusWidget()
    views = [fw] if fw is not None and page.isAncestorOf(fw) else []
    views += [v for v in page.findChildren(QGraphicsView) + page.findChildren(QAbstractItemView) if v.isVisibleTo(host)]
    for v in views:
        n = 0
        if isinstance(v, QGraphicsView) and v.scene() is not None:
            n = len(v.scene().selectedItems())
        elif isinstance(v, QAbstractItemView) and v.selectionModel() is not None:
            n = len(v.selectionModel().selectedRows()) or len({i.row() for i in v.selectionModel().selectedIndexes()})
        if n:
            return ("find" if "acr" in key else "style" if "style" in key else THING.get(entry, "row")), n
    return "", 0


def where(host):
    """Where the person is, in the app's own words: for the stamp."""
    from .mainwin import RAIL_OF
    out = {}
    try:
        page = host.stack.currentWidget()
        key = _key_of(host, page)
        entry = RAIL_OF.get(key, key)
        out.update(page=key, page_title=_title(key), entry=_title(entry))
        bar = next((b for b in page.findChildren(QTabBar) if b.isVisibleTo(host) and b.count() > 1), None)
        if bar is not None:
            out["tab"] = WN.words(bar.tabText(bar.currentIndex()))
        before, here = getattr(host, "_note_before", ("", 0.0)), getattr(host, "_note_here", ("", 0.0))
        if before[0]:
            out.update(from_page=before[0], from_title=_title(before[0]), from_s=max(0, int(time.monotonic() - here[1])))
        kind, n = _selected(host, page, entry, key)
        if kind:
            out.update(selected=kind, selected_n=n)
    except Exception:  # noqa: BLE001  a note is kept even when the page cannot say where it is
        diag.swallowed()
    try:
        import programs as PG, quickhomes as QH, unfiled as UF
        name = getattr(host, "effort_name", "")
        if not name or getattr(host, "ws", None) is None:
            out["home"] = "nothing open"
        elif QH.is_quick(host.efforts, name):
            out["home"] = "quick work"
        elif PG.is_program(host.efforts, name):
            out["home"] = "a program"
        elif UF.is_unfiled(host.efforts, name):
            out["home"] = "Unfiled"
        else:
            out["home"] = "an effort"
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return out


class NoteBox(QFrame):
    """The small box: one line, a kind that may be left empty, Enter keeps it, Esc leaves."""

    def __init__(self, host):
        super().__init__(host)
        self.host = host
        self.setObjectName("noteBox")
        self.back_to = None
        self.where = {}
        self.point = {}                             # 4.104.0: the control the note points at (pointat.describe)
        self.guard = None
        self.pointer = PA.Pointer(self)
        v = QVBoxLayout(self); v.setContentsMargins(D.SPACE["m"], D.SPACE["s"], D.SPACE["m"], D.SPACE["s"]); v.setSpacing(D.SPACE["xs"])
        row = QHBoxLayout(); v.addLayout(row)
        self.line = QLineEdit(); self.line.setPlaceholderText("Note this: one line about the app, then Enter")
        self.line.setMaxLength(WN.MAX_LINE); self.line.setMinimumWidth(420)
        self.line.returnPressed.connect(self.keep)
        row.addWidget(self.line, 1)
        self.kind = QComboBox(); self.kind.addItem("No kind", ""); self.kind.setToolTip("What kind of note it is. It can be left as it is.")
        for k in WN.KINDS:
            self.kind.addItem(k, k)
        row.addWidget(self.kind)
        self.pointed = D.label("", wrap=True)
        self.pointed.hide()
        v.addWidget(self.pointed)
        self.hint = D.label("Enter keeps it. Esc leaves. Click a control to point at it. About the app only: no document words or names.",
                            "muted", wrap=False)
        v.addWidget(self.hint)
        self.hide()

    def place(self):
        self.adjustSize()
        fw, host = self.back_to, self.host
        x, y = (host.width() - self.width()) // 2, 90
        if fw is not None and fw.isVisibleTo(host):
            p = fw.mapTo(host, fw.rect().topLeft())
            x = p.x() + min(40, max(0, fw.width() - self.width()))
            y = p.y() + min(fw.height(), 60) + 8
        self.move(max(8, min(x, host.width() - self.width() - 8)), max(8, min(y, host.height() - self.height() - 40)))

    def open(self):
        fw = QApplication.focusWidget()
        if fw is not self.line and fw is not self.kind:
            self.back_to = fw if fw is not None and fw.window() is self.host else None
        self.where = where(self.host)               # taken now: the page as it is when the key is pressed
        self.line.clear(); self.kind.setCurrentIndex(0)
        self.point, self.guard = {}, None
        self.pointed.hide()
        self.place(); self.show(); self.raise_()
        self.line.setFocus()
        self.pointer.start()

    def point_at(self, widget, pos):
        """A click on a control while the box is open: the note points at it. The control is not pressed."""
        if self.guard is None:
            try:
                self.guard = IL.guard_for(self.host, getattr(self.host, "config_dir", None))
            except Exception:  # noqa: BLE001
                diag.swallowed()
                self.guard = IL.Guard()
        got = PA.describe(self.host, widget, pos, self.guard)
        if not got:
            return {}
        self.point = got
        self.pointed.setText("Points at: " + PA.text_of(got).split(" | ")[0] + ". Click another control to change it.")
        self.pointed.show()
        self.adjustSize()
        self.move(max(8, min(self.x(), self.host.width() - self.width() - 8)), max(8, min(self.y(), self.host.height() - self.height() - 40)))
        self.raise_()
        self.line.setFocus()
        diag.activity("note_this_pointed")
        return got

    def leave(self):
        self.pointer.stop()
        self.hide()
        if self.back_to is not None:
            try:
                self.back_to.setFocus()
            except RuntimeError:                    # the widget is gone
                self.back_to = None

    def keep(self):
        """Keep the line as a note. Returns the note, or None when there is no line or notes are not kept now."""
        text = self.line.text()
        if not text.strip():
            return None
        try:
            guard = self.guard or IL.guard_for(self.host, getattr(self.host, "config_dir", None))
            _p, note = WN.add(text, guard, dict(self.where, point=self.point) if self.point else self.where, self.kind.currentData(),
                              app_version=getattr(self.host, "version", ""))
        except (WN.Blocked, ValueError, OSError) as e:
            self.leave()
            self.host.status(str(e) if not isinstance(e, OSError) else "The note could not be kept.")
            return None
        self.leave()
        self.point = {}
        self.host.toast(f"Noted ({note['n']})." if not note["held"] else
                        f"Noted ({note['n']}). It holds words from your documents or lists, so it stays out of Walk notes until reworded.")
        return note

    def keyPressEvent(self, ev):
        if ev.key() == Qt.Key_Escape:
            self.leave()
            return
        super().keyPressEvent(ev)


def open_box(host):
    """The key was pressed. Returns the box when it opened, else None (turned off, or notes are not kept now)."""
    if not is_on():
        host.status(OFF)
        return None
    why = WN.blocked()
    if why:
        host.status(why)
        return None
    box = getattr(host, "note_box", None)
    if box is None:
        box = host.note_box = NoteBox(host)
    if box.isVisible():                             # the key again: back to the line
        box.line.setFocus()
        return box
    diag.activity("note_this_opened")
    box.open()
    return box
