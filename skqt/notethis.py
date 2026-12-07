"""Note this (4.103.0, N1 of claude/stationkeeper-note-this-direction.md): one key on any page (Ctrl+Shift+F) opens a
small box where the person is working. One line, Enter, and the box is gone: the page, the selection and the keys are as
they were. No window, no page change, no question that must be answered. The app adds the stamp (walknotes.stamp): the
page and its tab, the page before it and how long ago, the kind of thing selected, what kind of home is open.

Off until Settings > Help and support turns it on (the direction's default: it ships turned off). Ctrl+Shift+I, which
opened Issues and ideas, opens the list of notes (skqt/walkview). Kind is offered beside the line and never required.

4.104.0 (N2): while the box is open, a click (4.111.0: an Alt+click) on a control in the main window does not press it; it goes on the note as
what the note points at (skqt/pointat). A second click points at the other control instead.

4.111.0 (N4 and error E5): a plain click works while the box is open; Alt+click points. Esc closes the box on every
page (a page's own Esc or Enter shortcut no longer takes the key from it).

4.105.0 (N3): Ctrl+Enter keeps the line as a thread, a note with several places, and a strip stays at the foot of the
window while it is open (skqt/notethread). With a thread open, Ctrl+Enter on an empty line adds the place he is on;
Enter is still a note by itself. Add this place on the strip opens the box with no line: click the control, Enter."""
import time

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QComboBox, QFrame, QGraphicsView, QHBoxLayout, QLineEdit,
                               QTabBar, QVBoxLayout)

import diag
import issuelog as IL
import walknotes as WN
from . import design as D
from . import notethread as NTH
from . import pointat as PA

KEY = "Ctrl+Shift+F"
LIST_KEY = "Ctrl+Shift+I"
SETTING = "note_this"
OFF = "Note this is turned off. Settings > Help and support turns it on."
HINT = ("Enter keeps it. Ctrl+Enter starts a thread: one note with several places. Esc leaves. Alt+click a control to "
        "point at it. About the app only: no document words or names.")
HINT_THREAD = ("Enter keeps it as a note of its own. Ctrl+Enter on an empty line adds this place to the open thread. Esc "
               "leaves. Alt+click a control to point at it. About the app only: no document words or names.")
HINT_PLACE = "Place {n} of the thread. Alt+click a control to point at it. Enter adds it. Esc leaves."
NEEDS_EMPTY = "A place is added with an empty line. Enter keeps this line as a note of its own."
THING = {"assign": "piece"}       # by the menu entry: Shred holds pieces; a page of acronyms finds, of styles styles; else a row


def is_on():
    from .modes import settings
    return bool(settings().get(SETTING))


def set_on(on):
    from .modes import save
    save(**{SETTING: bool(on)})
    diag.activity("note_this_switched")
    for w in QApplication.topLevelWidgets():        # 4.105.0: an open thread's strip goes and comes back with the switch
        if getattr(w, "note_strip", None) is not None:
            NTH.refresh(w)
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
    K = __import__("keys")                          # 4.133.0: settable on Settings > Keyboard shortcuts
    host.note_this_key = K.make("note_this", host, lambda: open_box(host))
    host.notes_key = K.make("walk_notes", host, lambda: host.open_notes())
    host._note_here, host._note_before = ("", time.monotonic()), ("", 0.0)

    def moved(_i):
        key = _key_of(host, host.stack.currentWidget())
        if key != host._note_here[0]:
            host._note_before, host._note_here = host._note_here, (key, time.monotonic())
            NTH.step(host, key)                     # 4.105.0: with a thread open, the page joins its route
    host.stack.currentChanged.connect(moved)
    NTH.install(host)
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
        self.place_mode = False                     # 4.105.0: opened by Add this place: no line, Enter adds the place
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFixedWidth(660)
        self.guard = None
        self.pointer = PA.Pointer(self)
        v = QVBoxLayout(self); v.setContentsMargins(D.SPACE["m"], D.SPACE["s"], D.SPACE["m"], D.SPACE["s"]); v.setSpacing(D.SPACE["xs"])
        row = QHBoxLayout(); v.addLayout(row)
        self.line = QLineEdit(); self.line.setPlaceholderText("Note this: one line about the app, then Enter")
        self.line.setMaxLength(WN.MAX_LINE); self.line.setMinimumWidth(420)
        self.line.returnPressed.connect(self.keep)
        self.line.installEventFilter(self)          # Ctrl+Enter: a thread, or a place of the open one
        row.addWidget(self.line, 1)
        self.kind = QComboBox(); self.kind.addItem("No kind", ""); self.kind.setToolTip("What kind of note it is. It can be left as it is.")
        for k in WN.KINDS:
            self.kind.addItem(k, k)
        row.addWidget(self.kind)
        self.pointed = D.label("", wrap=True)
        self.pointed.hide()
        v.addWidget(self.pointed)
        self.hint = D.label(HINT, "muted", wrap=True)
        v.addWidget(self.hint)
        self.hide()

    def fit(self):
        """As tall as what it shows (its labels wrap, and a line that is hidden takes no room)."""
        lay = self.layout()
        lay.activate()
        self.setFixedHeight(max(lay.totalHeightForWidth(self.width()), lay.totalMinimumSize().height()))

    def place(self):
        self.fit()
        fw, host = self.back_to, self.host
        x, y = (host.width() - self.width()) // 2, 90
        if self.place_mode:                         # 4.105.0: above the strip, clear of the page's controls
            x, y = host.width() - self.width() - 16, host.height() - self.height() - 60
        elif fw is not None and fw.isVisibleTo(host):
            p = fw.mapTo(host, fw.rect().topLeft())
            x = p.x() + min(40, max(0, fw.width() - self.width()))
            y = p.y() + min(fw.height(), 60) + 8
        self.move(max(8, min(x, host.width() - self.width() - 8)), max(8, min(y, host.height() - self.height() - 40)))

    def open(self, place=False):
        fw = QApplication.focusWidget()
        if fw is not self.line and fw is not self.kind and fw is not self and not self.isAncestorOf(fw or self.host):
            self.back_to = fw if fw is not None and fw.window() is self.host and not NTH.in_strip(self.host, fw) else None
        self.where = where(self.host)               # taken now: the page as it is when the key is pressed
        self.line.clear(); self.kind.setCurrentIndex(0)
        self.point, self.guard = {}, None
        self.pointed.hide()
        th = NTH.open_now(self.host)
        self.place_mode = bool(place and th)
        self.line.setVisible(not self.place_mode); self.kind.setVisible(not self.place_mode)
        self.hint.setText(HINT_PLACE.format(n=len(WN.places(th[1])) + 1) if self.place_mode else HINT_THREAD if th else HINT)
        self.place(); self.show(); self.raise_()
        (self if self.place_mode else self.line).setFocus()
        self.pointer.start()

    def point_at(self, widget, pos):
        """An Alt+click on a control while the box is open: the note points at it. The control is not pressed."""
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
        self.pointed.setText("Points at: " + PA.text_of(got).split(" | ")[0] + ". Alt+click another control to change it.")
        self.pointed.show()
        self.fit()
        self.move(max(8, min(self.x(), self.host.width() - self.width() - 8)), max(8, min(self.y(), self.host.height() - self.height() - 40)))
        self.raise_()
        (self if self.place_mode else self.line).setFocus()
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

    def _here(self, also):
        """Where he is and what he clicked, for the stamp. The other controls on the same action stay only when asked."""
        if not self.point:
            return self.where
        return dict(self.where, point=self.point if also else {k: v for k, v in self.point.items() if k not in ("also", "also_more")})

    def keep(self, thread=False):
        """Keep the line as a note, or as a thread (4.105.0). Returns the note, or None when there is no line or notes
        are not kept now."""
        if self.place_mode:
            return self.add_place()
        text = self.line.text()
        if not text.strip():
            return None
        kind = self.kind.currentData()
        try:
            guard = self.guard or IL.guard_for(self.host, getattr(self.host, "config_dir", None))
            path, note = WN.add(text, guard, self._here(thread or kind == "Duplicate"), kind,
                                app_version=getattr(self.host, "version", ""), thread=thread)
        except (WN.Blocked, ValueError, OSError) as e:
            self.leave()
            self.host.status(str(e) if not isinstance(e, OSError) else "The note could not be kept.")
            return None
        self.leave()
        self.point = {}
        held = "" if not note["held"] else " It holds words from your documents or lists, so it stays out of Walk notes until reworded."
        if thread:
            NTH.refresh(self.host)
            self.host.toast(f"Thread started ({note['n']}). Add each place as you meet it: the strip at the foot of the window." + held)
        else:
            self.host.toast(f"Noted ({note['n']})." + held)
        return note

    def ctrl_enter(self):
        """Ctrl+Enter: with no thread open, the line starts one; with one open, an empty line adds the place he is on."""
        th = NTH.open_now(self.host)
        if th is None:
            return self.keep(thread=True)
        if self.line.text().strip():
            self.host.status(NEEDS_EMPTY)
            return None
        return self.add_place()

    def add_place(self):
        """One more place on the open thread: where he is, and the control he clicked."""
        th = NTH.open_now(self.host)
        try:
            if th is None:
                raise ValueError("No thread is open.")
            note = WN.add_place(th[0], self._here(True))
        except (WN.Blocked, ValueError, OSError) as e:
            self.leave()
            self.host.status(str(e) if not isinstance(e, OSError) else "The place could not be kept.")
            return None
        self.leave()
        self.point = {}
        NTH.refresh(self.host)
        self.host.toast(f"Place {len(WN.places(note))} added to the thread.")
        return note

    def eventFilter(self, obj, ev):
        if obj is self.line and ev.type() == QEvent.KeyPress and ev.key() in (Qt.Key_Return, Qt.Key_Enter) \
                and ev.modifiers() & Qt.ControlModifier:
            self.ctrl_enter()
            return True
        return False

    def keyPressEvent(self, ev):
        if ev.key() == Qt.Key_Escape:
            self.leave()
            return
        if self.place_mode and ev.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.add_place()
            return
        super().keyPressEvent(ev)


def open_box(host, place=False):
    """The key was pressed (place=True: Add this place on the strip). Returns the box when it opened, else None (turned
    off, or notes are not kept now)."""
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
    if box.isVisible() and box.place_mode == bool(place):      # the key again: back to the line
        (box if box.place_mode else box.line).setFocus()
        return box
    if box.isVisible():
        box.leave()
    diag.activity("note_this_opened")
    box.open(place)
    return box
