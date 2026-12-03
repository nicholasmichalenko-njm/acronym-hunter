"""Note this, point at a control (4.104.0, N2 of claude/stationkeeper-note-this-direction.md): while the Note this box
is open, a click on a control in the main window does not press it. It goes on the note as what the note points at,
so "this button" is exact with no picture.

What a control is known by (a button had no internal name before this; about 1,070 are made with none):
  - made:   the file, line and function it was made in. design.button records it when the button is made (made_here).
            With the version in the note's stamp, that is one line of the code.
  - name:   the name the code keeps it under on its page ("AuthorsPage.send_btn", "Panel.rows[1]"), found when it is
            pointed at, by looking at what the parts it sits in hold. It does not change when the button is reworded.
  - words:  what the control says, as the app wrote it (walknotes.words: digits as #, a file-like label as "(a file)").
            Words that hold something this PC knows is content (the guard) are left out, and the note says so.
  - kind:   button, tick box, choice, tab, column heading, row, list, box, text box, page view, area.
  - inside: the nearest part of the page that is one of the app's own classes.
A row is named as a row of its list, never by what it holds; a box or a text box is never named by what is in it.

Nothing listens to the application's clicks except while the box is open (4.59.4 took the always-on filter out
because every event then ran Python code). No findChildren on parts Qt made itself (4.103.1's cause)."""
import os
import sys

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import (QAbstractButton, QAbstractItemView, QApplication, QCheckBox, QComboBox, QGraphicsView,
                               QHeaderView, QLineEdit, QPlainTextEdit, QRadioButton, QTabBar, QTabWidget, QTextEdit, QWidget)

import diag
import walknotes as WN

MADE = "sk_made"
NOT_HERE = {"design.py", "commandbar.py"}          # the helpers that make a button for a page: the page's own line is wanted
MOUSE = (QEvent.MouseButtonPress, QEvent.MouseButtonRelease, QEvent.MouseButtonDblClick)

def made_here(widget, depth=2):
    """Called where a control is made: keep the file, line and function of the page's own code on it."""
    try:
        f = sys._getframe(depth)
        while f is not None and os.path.basename(f.f_code.co_filename) in NOT_HERE:
            f = f.f_back
        if f is not None:
            widget.setProperty(MADE, f"{os.path.basename(f.f_code.co_filename)}:{f.f_lineno} {f.f_code.co_name}")
    except Exception:  # noqa: BLE001  a button is made even when its line cannot be told
        diag.swallowed()
    return widget


def _chain(w, host):
    out = []
    while w is not None:
        out.append(w)
        if w is host:
            break
        w = w.parentWidget()
    return out


def _held_as(widget, chain):
    """The name the code keeps the control under: 'Class.attribute', or 'Class.attribute[place]' in a list or dict."""
    for a in chain:
        try:
            held = vars(a)
        except TypeError:
            continue
        for k, v in held.items():
            if v is widget:
                return f"{type(a).__name__}.{k}"
        for k, v in held.items():
            if isinstance(v, (list, tuple)):
                for i, x in enumerate(v[:200]):
                    if x is widget:
                        return f"{type(a).__name__}.{k}[{i}]"
            elif isinstance(v, dict):
                for i, x in list(v.items())[:200]:
                    if x is widget and isinstance(i, (str, int)):
                        return f"{type(a).__name__}.{k}[{WN.words(i)}]"
    return ""


def _control(w, pos):
    """(the control, its kind, its words) for the widget under the click. pos is in the widget's own coordinates."""
    start, at = w, w.mapToGlobal(pos)
    while w is not None:
        if isinstance(w, QTabBar):
            i = w.tabAt(w.mapFromGlobal(at))
            tabs = w.parentWidget()
            return (tabs if isinstance(tabs, QTabWidget) else w), "tab", (w.tabText(i) if i >= 0 else "")
        if isinstance(w, QHeaderView):
            i = w.logicalIndexAt(w.viewport().mapFromGlobal(at))
            m = w.model()
            text = m.headerData(i, w.orientation(), Qt.DisplayRole) if m is not None and i >= 0 else ""
            view = w.parentWidget()
            return (view if isinstance(view, QAbstractItemView) else w), "column heading", str(text or "")
        if isinstance(w, QCheckBox):
            return w, "tick box", w.text() or w.toolTip()[:40]
        if isinstance(w, QRadioButton):
            return w, "choice", w.text() or w.toolTip()[:40]
        if isinstance(w, QAbstractButton):
            return w, "button", w.text() or w.toolTip()[:40]
        if isinstance(w, QComboBox):
            return w, "box", ""
        if isinstance(w, QLineEdit):
            return w, "text box", w.placeholderText()
        if isinstance(w, (QTextEdit, QPlainTextEdit)):
            return w, "text box", ""
        if isinstance(w, QAbstractItemView):
            hit = w.indexAt(w.viewport().mapFromGlobal(at)).isValid()
            return w, ("row" if hit else "list"), ""
        if isinstance(w, QGraphicsView):
            return w, "page view", ""
        w = w.parentWidget()
    return start, "area", ""


def describe(host, widget, pos, guard=None):
    """What a note points at, for the stamp: every value is the app's own word. {} when nothing can be said."""
    try:
        ctl, kind, text = _control(widget, pos)
        chain = _chain(ctl, host)
        out = {"kind": kind}
        said = WN.words(text)
        if said:
            if guard is not None and guard.find(str(text)):
                out["words_left_out"] = True
            else:
                out["words"] = said
        name = _held_as(ctl, chain[1:])
        if not name and ctl.objectName() and not ctl.objectName().startswith("qt_"):
            name = WN.words(ctl.objectName())
        if name and not (guard is not None and guard.find(name)):
            out["name"] = name
        made = ctl.property(MADE)
        if made:
            out["made"] = str(made)
        part = next((type(a).__name__ for a in chain[1:] if type(a).__module__.split(".")[0] in ("skqt", "__main__")
                     and a is not host), "")
        if part:
            out["inside"] = part
        return out
    except Exception:  # noqa: BLE001  a note is kept even when the control cannot be told
        diag.swallowed()
        return {}


def text_of(point):
    """One line for the box and for Walk notes (walknotes.point_text holds the words)."""
    return WN.point_text(point) if point else ""


class Pointer(QObject):
    """Listens to the application's clicks only while the box is open. A left click on the main window outside the box
    is taken (the control is not pressed) and handed to the box."""

    def __init__(self, box):
        super().__init__(box)
        self.box = box
        self.on = False

    def start(self):
        if not self.on:
            QApplication.instance().installEventFilter(self)
            self.on = True

    def stop(self):
        if self.on:
            QApplication.instance().removeEventFilter(self)
            self.on = False

    def eventFilter(self, obj, ev):
        try:
            if ev.type() not in MOUSE or not isinstance(obj, QWidget) or ev.button() != Qt.LeftButton:
                return False
            box, host = self.box, self.box.host
            if not box.isVisible():
                self.stop()
                return False
            if obj.window() is not host or obj is box or box.isAncestorOf(obj):
                return False                        # the box's own controls, and any other window (the Kind list)
            if ev.type() == QEvent.MouseButtonPress:
                box.point_at(obj, ev.position().toPoint())
            return True
        except Exception:  # noqa: BLE001  pointing never gets in the way of the app
            diag.swallowed()
            return False
