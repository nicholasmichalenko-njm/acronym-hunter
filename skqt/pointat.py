"""Note this, point at a control (4.104.0, N2 of claude/stationkeeper-note-this-direction.md): while the Note this box
is open, an Alt+click on a control in the main window does not press it (4.111.0, N4: a plain click presses as always). It goes on the note as what the note points at,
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

4.105.0 (N3): the other places an action is wired. design.button and the command bar are handed the action when a
control is made; wired() keeps the pair. does_of() names the action: a method by its class and name; a lambda by
what it calls (read from its code, so "lambda: self.send()" and "self.send" are the same action). same_action()
lists the other controls made so far that are wired to the same one. A control made another way, or wired after it
was made, is not known; neither is a page's part that has not been built yet.

Nothing listens to the application's clicks except while the box is open (4.59.4 took the always-on filter out
because every event then ran Python code). No findChildren on parts Qt made itself (4.103.1's cause)."""
import dis
import functools
import os
import sys
import weakref

import shiboken6

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (QAbstractButton, QAbstractItemView, QApplication, QCheckBox, QComboBox, QGraphicsView,
                               QHeaderView, QLineEdit, QPlainTextEdit, QRadioButton, QTabBar, QTabWidget, QTextEdit, QWidget)

import diag

MADE = "sk_made"


def _WN():
    """walknotes, loaded when a note is written (4.256.0, SR3: the SCIF build leaves it out; design.button needs only made_here)."""
    import walknotes
    return walknotes


NOT_HERE = {"design.py", "commandbar.py"}          # the helpers that make a button for a page: the page's own line is wanted
MOUSE = (QEvent.MouseButtonPress, QEvent.MouseButtonRelease, QEvent.MouseButtonDblClick)
POINT_MOD = Qt.AltModifier                        # 4.111.0: Alt+click points (Shift+click selects on many pages)
KEYS = (Qt.Key_Escape, Qt.Key_Return, Qt.Key_Enter)
WIRED = []                                         # [weak reference to a control or menu entry, its action, the action's name]
MAX_ALSO = 12
_prune_at = [4000]
_LOADS = ("LOAD_DEREF", "LOAD_FAST", "LOAD_GLOBAL", "LOAD_NAME", "LOAD_FAST_BORROW")
_ATTRS = ("LOAD_ATTR", "LOAD_METHOD")


def wired(control, fn):
    """Called where a control or a menu entry is given its action: keep the pair, so a note can say what else does
    the same. Costs one list entry; the action's name is worked out only when a note asks."""
    if fn is not None:
        try:
            WIRED.append([weakref.ref(control), fn, None])
            if len(WIRED) > _prune_at[0]:           # a page that makes its rows again and again: let the gone ones go
                _prune()
        except TypeError:
            diag.swallowed()
    return control


def _live(x):
    try:
        return x is not None and shiboken6.isValid(x)
    except Exception:  # noqa: BLE001
        return False


def _prune():
    WIRED[:] = [e for e in WIRED if _live(e[0]())]
    _prune_at[0] = max(4000, 2 * len(WIRED))


def does_of(fn, depth=0):
    """The name of an action, the same for every way of writing it: 'Class.method' or 'module.function', with the plain
    text and numbers it is called with. '' when it cannot be told."""
    try:
        if isinstance(fn, functools.partial):
            lead = does_of(fn.func, depth + 1)
            said = [repr(a) for a in fn.args if isinstance(a, (str, int)) and not isinstance(a, bool)]
            return lead + ("(" + ", ".join(said) + ")" if said else "") if lead else ""
        me = getattr(fn, "__self__", None)
        if me is not None and getattr(fn, "__name__", ""):
            return _named(me, fn.__name__)
        code = getattr(fn, "__code__", None)
        if code is None:
            return ""
        if fn.__name__ != "<lambda>":
            return f"{os.path.basename(code.co_filename).rsplit('.', 1)[0]}.{fn.__qualname__}"
        cells = dict(zip(code.co_freevars, fn.__closure__ or ()))
        args = code.co_varnames[:code.co_argcount]
        obj, started = None, False
        for ins in dis.get_instructions(code):
            if not started and ins.opname in _LOADS:
                name, started = ins.argval, True
                if name in cells:
                    try:
                        obj = cells[name].cell_contents
                    except ValueError:              # the cell is still empty
                        obj = None
                elif name in args:                  # lambda on, rid=3: the value given when it was made
                    at = args.index(name) - (len(args) - len(fn.__defaults__ or ()))
                    obj = fn.__defaults__[at] if at >= 0 else None
                else:
                    obj = fn.__globals__.get(name)
            elif started and ins.opname in _ATTRS:
                nxt = getattr(obj, ins.argval, None) if obj is not None else None
                if obj is not None and (nxt is None or callable(nxt)):
                    return _named(obj, ins.argval) + _texts(code)      # lambda: self.host.send("x") is Host.send('x')
                if obj is None:
                    break
                obj = nxt
            elif started and (ins.opname.startswith("CALL") or ins.opname == "PRECALL"):
                break
        if started and callable(obj) and depth < 2:                 # lambda: send(): the action is send itself
            lead = does_of(obj, depth + 1)
            if lead:
                return lead + _texts(code)
        return "~" + ".".join(code.co_names) + _texts(code) if code.co_names else ""   # as written, when it cannot be followed
    except Exception:  # noqa: BLE001  a note is kept even when an action cannot be named
        diag.swallowed()
        return ""


def _texts(code):
    said = [repr(c) for c in code.co_consts if isinstance(c, (str, int)) and not isinstance(c, bool) and c != ""]
    return "(" + ", ".join(said[:3]) + ")" if said else ""


def _named(obj, attr):
    lead = getattr(obj, "__name__", "").split(".")[-1] if type(obj).__name__ == "module" or isinstance(obj, type) else type(obj).__name__
    return f"{lead}.{attr}"


def _does(control):
    """The action a control was made with ('' when none is known)."""
    for e in WIRED:
        if e[0]() is control:
            if e[2] is None:
                e[2] = does_of(e[1])
            return e[2]
    return ""


def _page_of(host, chain):
    for a in chain:
        key = next((k for k, pg in getattr(host, "pages", {}).items() if pg is a), "")
        if key:
            return key
    return ""


def _one(host, x, guard):
    """A control or a menu entry made elsewhere, as a note lists it: every value is the app's own word."""
    if isinstance(x, QAction):
        at = x.parent() if isinstance(x.parent(), QWidget) else None
        out = {"kind": "menu entry"}
        text = x.text()
        chain = _chain(at.parentWidget(), host) if at is not None and at.parentWidget() is not None else []
        name = _held_as(at, chain) if at is not None else ""
    else:
        chain = _chain(x, host)
        _ctl, kind, text = _control(x, x.rect().center())
        out = {"kind": kind}
        name = _held_as(x, chain[1:])
    if not chain or chain[-1] is not host:
        return None                                 # not in the main window (a dialog's own button, or not placed yet)
    said = _WN().words(text)
    if said:
        if guard is not None and guard.find(str(text)):
            out["words_left_out"] = True
        else:
            out["words"] = said
    if name and not (guard is not None and guard.find(name)):
        out["name"] = name
    if x.property(MADE):
        out["made"] = str(x.property(MADE))
    key = _page_of(host, chain)
    if key:
        from .mainwin import TITLES
        out["page"], out["page_title"] = key, TITLES.get(key, ("", ""))[0] or key
    return out


def same_action(host, control, guard=None):
    """The other controls and menu entries in the main window wired to the action this control was made with:
    [{"kind", "words", "name", "made", "page", "page_title"}], at most MAX_ALSO (the count beyond is the caller's)."""
    try:
        does = _does(control)
        if not does:
            return []
        out = []
        _prune()
        for e in WIRED:
            x = e[0]()
            if x is control:
                continue
            if e[2] is None:
                e[2] = does_of(e[1])
            if e[2] != does:
                continue
            try:
                got = _one(host, x, guard)
            except RuntimeError:                    # the control is gone
                got = None
            if got:
                out.append(got)
        return sorted(out, key=lambda a: (a.get("page_title", ""), a.get("name", ""), a.get("words", "")))
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return []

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
                        return f"{type(a).__name__}.{k}[{_WN().words(i)}]"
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
        said = _WN().words(text)
        if said:
            if guard is not None and guard.find(str(text)):
                out["words_left_out"] = True
            else:
                out["words"] = said
        name = _held_as(ctl, chain[1:])
        if not name and ctl.objectName() and not ctl.objectName().startswith("qt_"):
            name = _WN().words(ctl.objectName())
        if name and not (guard is not None and guard.find(name)):
            out["name"] = name
        made = ctl.property(MADE)
        if made:
            out["made"] = str(made)
        part = next((type(a).__name__ for a in chain[1:] if type(a).__module__.split(".")[0] in ("skqt", "__main__")
                     and a is not host), "")
        if part:
            out["inside"] = part
        also = same_action(host, ctl, guard)        # 4.105.0: kept on a thread's place, and on a note of kind Duplicate
        if also:
            out["also"] = also[:MAX_ALSO]
            if len(also) > MAX_ALSO:
                out["also_more"] = len(also) - MAX_ALSO
        return out
    except Exception:  # noqa: BLE001  a note is kept even when the control cannot be told
        diag.swallowed()
        return {}


def text_of(point):
    """One line for the box and for Walk notes (walknotes.point_text holds the words)."""
    return _WN().point_text(point) if point else ""


class Pointer(QObject):
    """Listens to the application's clicks and keys only while the box is open. 4.111.0 (N4, his answer of 2026-12-04):
    an Alt+click on the main window outside the box is taken (the control is not pressed) and handed to the box; a plain
    click, and Shift+click, do their own job. Esc closes the box wherever the keyboard is in the main window, and Esc,
    Enter and Ctrl+Enter in the box reach the box before a page's own shortcut for the same key (error E5: Shred's page
    view keeps Esc and Enter as window-wide shortcuts, which took the key from the box's line)."""

    def __init__(self, box):
        super().__init__(box)
        self.box = box
        self.on = False
        self.taking = False                         # an Alt+click's press was taken: its release and double click too

    def start(self):
        if not self.on:
            QApplication.instance().installEventFilter(self)
            self.on = True

    def stop(self):
        if self.on:
            QApplication.instance().removeEventFilter(self)
            self.on = False
        self.taking = False

    def _key(self, obj, ev):
        box, host = self.box, self.box.host
        if ev.key() not in KEYS or obj.window() is not host:
            return False                            # another window (the Kind list, a dialog): its own keys
        mine = obj is box or box.isAncestorOf(obj)
        if ev.type() == QEvent.ShortcutOverride:
            if ev.key() == Qt.Key_Escape or mine:   # the key goes to the box, not to a page's shortcut
                ev.accept()
            return False
        if ev.key() == Qt.Key_Escape:               # a key press: Esc closes the box wherever the keyboard is
            box.leave()
            return True
        return False

    def eventFilter(self, obj, ev):
        try:
            t = ev.type()
            if t in (QEvent.ShortcutOverride, QEvent.KeyPress) and isinstance(obj, QWidget):
                if not self.box.isVisible():
                    self.stop()
                    return False
                return self._key(obj, ev)
            if t not in MOUSE or not isinstance(obj, QWidget) or ev.button() != Qt.LeftButton:
                return False
            box, host = self.box, self.box.host
            if not box.isVisible():
                self.stop()
                return False
            if obj.window() is not host or obj is box or box.isAncestorOf(obj):
                return False                        # the box's own controls, and any other window (the Kind list)
            if t == QEvent.MouseButtonPress:
                self.taking = bool(ev.modifiers() & POINT_MOD)
                if not self.taking:
                    return False                    # a plain click does its own job
                box.point_at(obj, ev.position().toPoint())
                return True
            if self.taking:
                if t == QEvent.MouseButtonRelease:
                    self.taking = False
                return True
            return False
        except Exception:  # noqa: BLE001  pointing never gets in the way of the app
            diag.swallowed()
            return False
