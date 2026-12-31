"""The topics of a note, on screen (4.330.0, NT-1): a chip with the topic's color and always its name; the button that gives a
note its topics; and Topics, where the Global set and the effort's own are named, colored, added and removed.

Topics(host, ids): the chips and the button; ids() in the order given, changed(ids) when a person changes them.
TopicsDialog(host): both sets. A Global change reaches every effort, and every PC that reads the Global Standards.
notetopics.py holds the rules (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QColorDialog, QDialog, QDialogButtonBox, QHBoxLayout, QInputDialog, QLabel, QMenu, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget

import diag
import effortrec as R
import notetopics as NT
from . import design as D
from .titlecase import keep
from .adaptive import FlowLayout

COLOR_NAMES = ("Blue", "Teal", "Green", "Amber", "Orange", "Red", "Pink", "Violet", "Indigo", "Gray")


def _rec(host):
    return R.Record(host.ws.root) if getattr(host, "ws", None) is not None else None


def chip(t):
    x = keep(QLabel(t["name"])); x.setObjectName("topicChip"); x.setTextFormat(Qt.PlainText); x.setMinimumHeight(28)
    D.themed(x, lambda k, c=t["color"]: f"QLabel#topicChip{{background:{k['surface2']};color:{k['text']};border-left:4px solid {c};border-radius:4px;padding:2px 8px}}")
    return x


class Topics(QWidget):
    changed = Signal(list)

    def __init__(self, host, ids=(), words="Topics"):
        super().__init__()
        self.host, self._ids = host, list(ids)
        self.flow = FlowLayout(self, D.SPACE["s"])
        self.btn = D.button(words, "ghost", None, "What the note is about. A note can have several; the first gives it its color")
        self.menu = QMenu(self.btn); self.menu.aboutToShow.connect(self.fill_menu); self.btn.setMenu(self.menu)
        self.chips = []
        self.flow.addWidget(self.btn)
        self.draw()

    def ids(self):
        return list(self._ids)

    def set_ids(self, ids):
        self._ids = list(ids or ())
        self.draw()

    def look(self):
        rec = _rec(self.host)
        return NT.book(rec, self.host.config_dir) if rec is not None else {}

    def draw(self):
        look = self.look()
        for c in self.chips:
            self.flow.removeWidget(c); c.hide(); c.deleteLater()
        self.flow.removeWidget(self.btn)
        self.chips = [chip(look[i]) for i in self._ids if i in look]
        for c in self.chips:
            self.flow.addWidget(c)
        self.flow.addWidget(self.btn)
        self.btn.setAccessibleName("Topics: " + (", ".join(c.text() for c in self.chips) or "none"))

    def fill_menu(self):
        self.menu.clear()
        rec = _rec(self.host)
        rows, look = NT.offered(rec, self.host.config_dir), self.look()
        rows += [look[i] for i in self._ids if i in look and i not in {t["id"] for t in rows}]      # one removed since, still here
        for t in rows:
            a = self.menu.addAction(D.dot_icon(t["color"]), t["name"].replace("&", "&&"), lambda i=t["id"]: self.toggle(i))
            a.setCheckable(True); a.setChecked(t["id"] in self._ids)
        self.menu.addSeparator()
        self.menu.addAction("New Topic for This Effort...", self.new)
        return self.menu

    def toggle(self, tid):
        self._ids = [i for i in self._ids if i != tid] if tid in self._ids else self._ids + [tid]
        self.draw()
        self.changed.emit(self.ids())

    def new(self, name=None):
        if name is None:
            name, ok = QInputDialog.getText(self, "New Topic", "Its name:")
            if not ok:
                return None
        rec = _rec(self.host)
        t = NT.find(rec, self.host.config_dir, name)
        tid = t["id"] if t else NT.add_own(rec, name, config_dir=self.host.config_dir)
        if tid and NT.cut(name) and hasattr(self.host, "status"):
            self.host.status(NT.cut(name))
        if tid and tid not in self._ids:
            self.toggle(tid)
        return tid


class TopicsDialog(QDialog):
    def __init__(self, host, parent=None):
        super().__init__(parent or host)
        self.host, self.shared_changed = host, False
        self.setWindowTitle("Topics"); self.resize(520, 460)
        v = QVBoxLayout(self); v.setSpacing(D.SPACE["s"])
        v.addWidget(D.label("A Global topic is in every effort. Removing one keeps it on the notes that have it.", "muted"))
        self.list = QTreeWidget(); self.list.setHeaderHidden(True); self.list.setRootIsDecorated(False); self.list.setAccessibleName("Topics")
        self.list.currentItemChanged.connect(lambda *_a: self._ready()); v.addWidget(self.list, 1)
        self.says = D.label("", "muted"); v.addWidget(self.says)
        r = QHBoxLayout(); v.addLayout(r)
        self.add_btn = D.button("Add", None, None, "A topic for every effort, or for this one"); m = QMenu(self.add_btn)
        m.addAction("Global Topic...", lambda: self.add(glob=True))
        self.own_act = m.addAction("Topic for This Effort...", lambda: self.add(glob=False)); self.own_act.setEnabled(_rec(host) is not None)
        self.add_btn.setMenu(m)
        self.name_btn = D.button("Rename...", None, lambda: self.rename())
        self.color_btn = D.button("Color", None, None, "Its color. The name always shows with it"); cm = QMenu(self.color_btn)
        for c, n in zip(NT.COLORS, COLOR_NAMES):
            cm.addAction(D.dot_icon(c), n, lambda c=c: self.color(c))
        cm.addSeparator(); cm.addAction("Another Color...", lambda: self.color())
        self.color_btn.setMenu(cm)
        self.gone_btn = D.button("Remove", None, lambda: self.remove())
        for b in (self.add_btn, self.name_btn, self.color_btn, self.gone_btn):
            r.addWidget(b)
        r.addStretch(1)
        bb = QDialogButtonBox(QDialogButtonBox.Close); bb.rejected.connect(self.reject); v.addWidget(bb)
        self.fill()

    def fill(self, pick=None):
        self.list.clear()
        rec = _rec(self.host)
        for head, glob, rows in (("Global", True, NT.shared(self.host.config_dir)), ("This Effort", False, NT.own(rec) if rec is not None else [])):
            if not rows and not glob:
                continue
            top = QTreeWidgetItem([head]); top.setFlags(Qt.ItemIsEnabled); f = top.font(0); f.setBold(True); top.setFont(0, f)
            self.list.addTopLevelItem(top)
            for t in rows:
                it = QTreeWidgetItem([t["name"]]); it.setIcon(0, D.dot_icon(t["color"])); it.setData(0, Qt.UserRole, (t["id"], glob)); top.addChild(it)
                if t["id"] == pick:
                    self.list.setCurrentItem(it)
        self.list.expandAll()
        self._ready()

    def pick(self, tid):
        self.fill(tid)
        return self.now()[0] == tid

    def now(self):
        it = self.list.currentItem()
        return (it.data(0, Qt.UserRole) if it is not None else None) or (None, False)

    def _ready(self):
        for b in (self.name_btn, self.color_btn, self.gone_btn):
            b.setEnabled(self.now()[0] is not None)

    def _did(self, tid, ok, glob, no="", yes=""):
        if not ok and glob and not NT.writable(self.host.config_dir):
            no = "The Global topics can't be read right now, so nothing was changed. Try again in a moment."
        self.says.setText(yes if ok else no)
        self.shared_changed = self.shared_changed or bool(ok and glob)
        if ok:
            self.fill(tid)
        return ok

    def add(self, name=None, glob=True):
        if name is None:
            name, ok = QInputDialog.getText(self, "Global Topic" if glob else "Topic for This Effort", "Its name:")
            if not ok:
                return None
        rec, cfg = _rec(self.host), self.host.config_dir
        t = NT.find(rec, cfg, name) if rec is not None else next((x for x in NT.shared(cfg) if x["name"].casefold() == name.strip().casefold()), None)
        tid = None if t is not None else NT.add_shared(cfg, name) if glob else NT.add_own(rec, name, config_dir=cfg)
        self._did(tid, tid is not None, glob, f"{t['name']} is a topic already." if t is not None else "A topic needs a name.", NT.cut(name))
        return tid

    def rename(self, name=None):
        tid, glob = self.now()
        if name is None:
            name, ok = QInputDialog.getText(self, "Rename", "Its name, everywhere it is used:", text=self.list.currentItem().text(0))
            if not ok:
                return False
        ok = NT.change_shared(self.host.config_dir, tid, name=name) if glob else NT.change_own(_rec(self.host), tid, name=name, config_dir=self.host.config_dir)
        return self._did(tid, ok, glob, "That name is in use, or empty.", NT.cut(name))

    def color(self, c=None):
        tid, glob = self.now()
        if c is None:
            q = QColorDialog.getColor(QColor(NT.COLORS[0]), self, "Color")
            if not q.isValid():
                return False
            c = q.name()
        return self._did(tid, NT.change_shared(self.host.config_dir, tid, color=c) if glob else NT.change_own(_rec(self.host), tid, color=c), glob)

    def remove(self):
        tid, glob = self.now()
        return self._did(None, NT.remove_shared(self.host.config_dir, tid) if glob else NT.remove_own(_rec(self.host), tid), glob)


def open_topics(host, parent=None, run=True):
    d = TopicsDialog(host, parent)
    if run:
        d.exec()
        if d.shared_changed:
            __import__("skqt.globalview", fromlist=["x"]).share_now(host)
            diag.activity("note_topics_shared")
    return d
